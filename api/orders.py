"""Python function: orders. GET /api/orders, POST /api/orders {"action": "place" | "pay" | "confirm" | "cancel", ...}"""
import json
import re
import secrets
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import require_user
from _lib.db import transaction
from _lib.orders import (
    PENDING,
    cancel_order,
    order_placed,
    recent_pending,
    settle,
    settle_quietly,
    show_orders,
    start_payment,
)
from _lib.services import env, features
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


class handler(JsonHandler):
    def get(self, query):
        with transaction() as db:
            user = require_user(self, db)
            pending = recent_pending(db, user["id"])
        settle_quietly(pending)
        with transaction() as db:
            rows = db.all("SELECT * FROM orders WHERE user_id = ? ORDER BY created DESC, id", user["id"])
            return {"orders": show_orders(db, rows)}

    def post(self, data):
        action = data.get("action")
        if action == "place":
            return self.place(data)
        if action not in ("pay", "confirm", "cancel"):
            raise ValueError("Unknown action")

        order_id = text_field(data, "id")
        with transaction() as db:
            user = require_user(self, db)
            if not db.one("SELECT 1 AS yes FROM orders WHERE id = ? AND user_id = ?", order_id, user["id"]):
                raise ApiError(404, "Order not found")
        if action == "cancel":
            cancel_order(order_id, ("Placed", PENDING))
            return self.current(order_id)
        settle(order_id)
        reply = self.current(order_id)
        if action == "pay" and reply["order"]["status"] == PENDING:
            if not features()["online"]:
                raise ApiError(503, "Online payment is not set up yet")
            reply["checkout"] = {
                "key": env("RAZORPAY_KEY_ID"),
                "order_id": start_payment(order_id),
                "amount": round(reply["order"]["total"] * 100),
            }
        return reply

    def current(self, order_id):
        with transaction() as db:
            order = db.one("SELECT * FROM orders WHERE id = ?", order_id)
            credits = db.one("SELECT credits FROM users WHERE id = ?", order["user_id"])["credits"]
            return {"order": show_orders(db, [order])[0], "credits": credits / 100}

    def place(self, data):
        cart = clean_cart(PRODUCTS, data.get("items"))
        address = clean_address(data.get("address"))
        discount = check_discount(text_field(data, "code"))
        # The same key sent twice (double click, retry) returns the first order
        key = text_field(data, "key", 80)
        if not key:
            raise ValueError("Missing order key")
        online = data.get("payment") == "online"
        if online and not features()["online"]:
            raise ApiError(503, "Online payment is not set up yet")
        items = [
            {**item, "name": PRODUCTS_BY_ID[item["id"]]["name"], "price": PRODUCTS_BY_ID[item["id"]]["price"]}
            for item in cart
        ]
        with transaction() as db:
            user = require_user(self, db)
            credits = user["credits"] if data.get("useCredits") is True else 0
            bill = make_bill(PRODUCTS, cart, discount["code"], credits)
            online = online and bill["total"] > 0
            order_id = "FS-" + secrets.token_hex(4).upper()
            added = db.run(
                """INSERT INTO orders (id, user_id, request_key, items, address, code, subtotal, discount,
                   credits_used, total, payment, status, created)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING""",
                order_id, user["id"], key, json.dumps(items), json.dumps(address),
                discount["code"] if discount["valid"] else "", bill["subtotal"], bill["discount"],
                bill["credits_used"], bill["total"], "Online" if online else "Cash on Delivery",
                PENDING if online else "Placed", int(time.time()),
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
        if added and not online:
            order_placed(order["id"])
        return self.current(order["id"])
