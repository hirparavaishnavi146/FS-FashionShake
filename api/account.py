"""Python function: the signed-in shopper. GET /api/account, POST /api/account {"cart", "favorites"}"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import find_user, is_owner, is_verified, require_user
from _lib.db import transaction
from _lib.services import features
from _lib.shop import clean_cart
from _lib.web import PRODUCTS, PRODUCTS_BY_ID, JsonHandler


class handler(JsonHandler):
    def get(self, query):
        with transaction() as db:
            user = find_user(self, db)
            verified = user and is_verified(db, user["id"])
            owner = user and is_owner(db, user)
        if not user:
            return {"user": None, "features": features()}
        return {
            "user": {"name": user["name"], "email": user["email"], "verified": verified, "isOwner": owner},
            "features": features(),
            "credits": user["credits"] / 100,
            "cart": json.loads(user["cart"]),
            "favorites": json.loads(user["favorites"]),
        }

    def post(self, data):
        cart = clean_cart(PRODUCTS, data.get("cart"), allow_empty=True)
        favorites = data.get("favorites")
        if not isinstance(favorites, list) or any(
            type(f) is not int or f not in PRODUCTS_BY_ID for f in favorites
        ):
            raise ValueError("Invalid favorites")
        with transaction() as db:
            user = require_user(self, db)
            db.run(
                "UPDATE users SET cart = ?, favorites = ? WHERE id = ?",
                json.dumps(cart), json.dumps(sorted(set(favorites))), user["id"],
            )
        return {"ok": True}
