"""Python function: the shop owner's page. GET /api/admin, POST /api/admin {"action": ..., "id": ...}"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import require_owner
from _lib.db import transaction
from _lib.mail import send_email
from _lib.orders import (
    PENDING,
    STEPS,
    cancel_order,
    email_order,
    recent_pending,
    settle,
    settle_quietly,
    show_orders,
)
from _lib.services import features, ready
from _lib.shop import text_field
from _lib.web import PRODUCTS_BY_ID, ApiError, JsonHandler


class handler(JsonHandler):
    def get(self, query):
        with transaction() as db:
            require_owner(self, db)
            if query.get("photos"):
                row = db.one("SELECT photos FROM buybacks WHERE id = ?", query["photos"])
                return {"photos": json.loads(row["photos"]) if row else []}
            pending = recent_pending(db)
        settle_quietly(pending)
        return self.everything()

    def everything(self):
        with transaction() as db:
            rows = db.all(
                """SELECT o.*, u.email FROM orders o JOIN users u ON u.id = o.user_id
                   ORDER BY o.created DESC, o.id LIMIT 200"""
            )
            orders = [{**shown, "email": row["email"]} for shown, row in zip(show_orders(db, rows), rows)]
            buybacks = db.all(
                """SELECT b.id AS reference, b.quantity, b.description, b.credits, b.created, u.name, u.email,
                   COALESCE(s.status, 'Approved') AS status, LENGTH(b.photos) > 2 AS has_photos
                   FROM buybacks b JOIN users u ON u.id = b.user_id
                   LEFT JOIN buyback_status s ON s.buyback_id = b.id ORDER BY b.created DESC, b.id LIMIT 200"""
            )
            reviews = db.all(
                """SELECT r.id, r.product_id, r.rating, r.comment, r.created, u.name FROM product_reviews r
                   JOIN users u ON u.id = r.user_id ORDER BY r.created DESC, r.id LIMIT 200"""
            )
            sales = db.one(
                "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total FROM orders WHERE status NOT IN ('Cancelled', ?)",
                PENDING,
            )
            open_orders = db.one("SELECT COUNT(*) AS n FROM orders WHERE status IN ('Placed', 'Packed', 'Shipped')")
            customers = db.one("SELECT COUNT(*) AS n FROM users")
        return {
            "stats": {
                "sales": int(sales["total"]) / 100, "orders": sales["n"],
                "open": open_orders["n"], "customers": customers["n"],
            },
            "orders": orders,
            "buybacks": [
                {**b, "credits": b["credits"] / 100, "has_photos": bool(b["has_photos"])} for b in buybacks
            ],
            "reviews": [{**r, "product": PRODUCTS_BY_ID[r["product_id"]]["name"]} for r in reviews],
            "setup": {
                **features(),
                "email": ready("SMTP_USER", "SMTP_PASSWORD"),
                "label": ready("SHOP_ADDRESS"),
            },
        }

    def post(self, data):
        with transaction() as db:
            require_owner(self, db)
        action, item = data.get("action"), text_field(data, "id")
        if action == "advance":
            self.advance(item)
        elif action == "cancel":
            cancel_order(item, ("Placed", "Packed", PENDING))
        elif action == "retry-refund":
            settle(item)
        elif action in ("approve", "reject"):
            self.decide(item, action == "approve")
        elif action == "delete-review":
            with transaction() as db:
                db.run("DELETE FROM product_reviews WHERE id = ?", item)
        else:
            raise ValueError("Unknown action")
        return self.everything()

    def advance(self, order_id):
        with transaction() as db:
            order = db.one("SELECT status FROM orders WHERE id = ?", order_id)
            if not order or order["status"] not in STEPS[:-1]:
                raise ApiError(409, "This order cannot be moved forward")
            status = STEPS[STEPS.index(order["status"]) + 1]
            if not db.run("UPDATE orders SET status = ? WHERE id = ? AND status = ?", status, order_id, order["status"]):
                raise ApiError(409, "This order was just changed. Please look again.")
        email_order(order_id, f"Order {status.lower()}", f"Your order is now {status.lower()}.")

    def decide(self, reference, approved):
        status = "Approved" if approved else "Rejected"
        with transaction() as db:
            if not db.run(
                "UPDATE buyback_status SET status = ? WHERE buyback_id = ? AND status = 'Pending'", status, reference
            ):
                raise ApiError(409, "This request was already decided")
            row = db.one(
                "SELECT b.credits, b.user_id, u.name, u.email FROM buybacks b JOIN users u ON u.id = b.user_id WHERE b.id = ?",
                reference,
            )
            if approved:
                db.run("UPDATE users SET credits = credits + ? WHERE id = ?", row["credits"], row["user_id"])
        send_email(row["email"], f"Buy-Back {status.lower()}: {reference}", [
            f"Hi {row['name']},",
            f"₹{row['credits'] // 100} credits were added to your account." if approved
            else "Sorry, we could not accept these items.",
        ])
