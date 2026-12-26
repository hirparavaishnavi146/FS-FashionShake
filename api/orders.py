"""Python function: orders. GET /api/orders, POST /api/orders {"action": "place" | "cancel", ...}"""
import json
import re
import secrets
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import require_user
from _lib.db import transaction
from _lib.shop import check_discount, clean_cart, make_bill, text_field
from _lib.web import PRODUCTS, PRODUCTS_BY_ID, ApiError, JsonHandler


def clean_address(data):
    if not isinstance(data, dict):
        raise ValueError("Enter your delivery address")
    address = {key: text_field(data, key).strip() for key in ("name", "phone", "line", "city", "pincode")}
    if not all(address.values()):
        raise ValueError("Fill in the full delivery address")
    if not re.fullmatch(r"[6-9][0-9]{9}", address["phone"]):
        raise ValueError("Enter a 10-digit mobile number")
    if not re.fullmatch(r"[1-9][0-9]{5}", address["pincode"]):
        raise ValueError("Enter a 6-digit PIN code")
    return address


def show(order):
    return {
        "id": order["id"],
        "items": json.loads(order["items"]),
        "address": json.loads(order["address"]),
        "code": order["code"],
        "subtotal": order["subtotal"] / 100,
        "discount": order["discount"] / 100,
        "creditsUsed": order["credits_used"] / 100,
        "total": order["total"] / 100,
        "payment": order["payment"],
        "status": order["status"],
        "created": order["created"],
    }


class handler(JsonHandler):
    def get(self, query):
        with transaction() as db:
            user = require_user(self, db)
            rows = db.all("SELECT * FROM orders WHERE user_id = ? ORDER BY created DESC, id", user["id"])
        return {"orders": [show(row) for row in rows]}

    def post(self, data):
        if data.get("action") == "place":
            return self.place(data)
        if data.get("action") == "cancel":
            return self.cancel(text_field(data, "id"))
        raise ValueError("Unknown action")

    def place(self, data):
        cart = clean_cart(PRODUCTS, data.get("items"))
        address = clean_address(data.get("address"))
        discount = check_discount(text_field(data, "code"))
        # The same key sent twice (double click, retry) returns the first order
        key = text_field(data, "key", 80)
        if not key:
            raise ValueError("Missing order key")
        items = [
            {**item, "name": PRODUCTS_BY_ID[item["id"]]["name"], "price": PRODUCTS_BY_ID[item["id"]]["price"]}
            for item in cart
        ]
        with transaction() as db:
            user = require_user(self, db)
            credits = user["credits"] if data.get("useCredits") is True else 0
            bill = make_bill(PRODUCTS, cart, discount["code"], credits)
            added = db.run(
                """INSERT INTO orders (id, user_id, request_key, items, address, code, subtotal, discount,
                   credits_used, total, payment, status, created)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING""",
                "FS-" + secrets.token_hex(4).upper(), user["id"], key, json.dumps(items), json.dumps(address),
                discount["code"] if discount["valid"] else "", bill["subtotal"], bill["discount"],
                bill["credits_used"], bill["total"], "Cash on Delivery", "Placed", int(time.time()),
            )
            if added:
                paid = db.run(
                    "UPDATE users SET credits = credits - ?, cart = '[]' WHERE id = ? AND credits >= ?",
                    bill["credits_used"], user["id"], bill["credits_used"],
                )
                if not paid:
                    raise ApiError(409, "Your credits changed. Please try again.")
            order = db.one("SELECT * FROM orders WHERE user_id = ? AND request_key = ?", user["id"], key)
            if not order:
                raise ApiError(409, "Please try again.")
            left = db.one("SELECT credits FROM users WHERE id = ?", user["id"])["credits"]
        return {"order": show(order), "credits": left / 100}

    def cancel(self, order_id):
        with transaction() as db:
            user = require_user(self, db)
            changed = db.run(
                "UPDATE orders SET status = 'Cancelled' WHERE id = ? AND user_id = ? AND status = 'Placed'",
                order_id, user["id"],
            )
            if not changed:
                raise ApiError(409, "This order cannot be cancelled")
            order = db.one("SELECT * FROM orders WHERE id = ?", order_id)
            db.run("UPDATE users SET credits = credits + ? WHERE id = ?", order["credits_used"], user["id"])
            left = db.one("SELECT credits FROM users WHERE id = ?", user["id"])["credits"]
        return {"order": show(order), "credits": left / 100}
