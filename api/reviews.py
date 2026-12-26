"""Python function: product reviews. GET /api/reviews?productId=1, POST {"productId", "rating", "comment"}"""
import json
import secrets
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import find_user, require_user
from _lib.db import transaction
from _lib.shop import text_field
from _lib.web import PRODUCTS_BY_ID, ApiError, JsonHandler


def has_bought(db, user_id, product_id):
    rows = db.all(
        "SELECT items FROM orders WHERE user_id = ? AND status NOT IN ('Cancelled', 'Payment Pending')", user_id
    )
    return any(item["id"] == product_id for row in rows for item in json.loads(row["items"]))


def short_name(name):
    first, *rest = name.split()
    return f"{first} {rest[-1][0]}." if rest else first


def show(db, user, product_id):
    rows = db.all(
        """SELECT r.id, r.user_id, r.rating, r.comment, r.created, u.name FROM product_reviews r
           JOIN users u ON u.id = r.user_id WHERE r.product_id = ? ORDER BY r.created DESC, r.id LIMIT 100""",
        product_id,
    )
    total = db.one(
        "SELECT COUNT(*) AS n, COALESCE(SUM(rating), 0) AS stars FROM product_reviews WHERE product_id = ?", product_id
    )
    return {
        "count": total["n"],
        "average": round(int(total["stars"]) / total["n"], 1) if total["n"] else None,
        "canReview": bool(user) and has_bought(db, user["id"], product_id),
        "reviews": [
            {
                "id": r["id"], "name": short_name(r["name"]), "rating": r["rating"], "comment": r["comment"],
                "created": r["created"], "mine": bool(user) and r["user_id"] == user["id"],
            }
            for r in rows
        ],
    }


class handler(JsonHandler):
    def get(self, query):
        product_id = int(query.get("productId", ""))
        if product_id not in PRODUCTS_BY_ID:
            raise ApiError(404, "Product not found")
        with transaction() as db:
            return show(db, find_user(self, db), product_id)

    def post(self, data):
        product_id, rating = data.get("productId"), data.get("rating")
        comment = text_field(data, "comment", 1000).strip()
        if type(product_id) is not int or product_id not in PRODUCTS_BY_ID:
            raise ValueError("Unknown product")
        if type(rating) is not int or not 1 <= rating <= 5:
            raise ValueError("Choose 1 to 5 stars")
        if not comment:
            raise ValueError("Write a few words about the product")
        with transaction() as db:
            user = require_user(self, db)
            if not has_bought(db, user["id"], product_id):
                raise ApiError(403, "Only customers who ordered this product can review it")
            db.run(
                """INSERT INTO product_reviews VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT (user_id, product_id) DO UPDATE
                   SET rating = excluded.rating, comment = excluded.comment, created = excluded.created""",
                secrets.token_hex(12), user["id"], product_id, rating, comment, int(time.time()),
            )
            return show(db, user, product_id)
