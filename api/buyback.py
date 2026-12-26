"""Python function: sell old clothes for credits. GET, POST /api/buyback {"quantity", "description", "photos"}"""
import json
import re
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import require_user
from _lib.db import transaction
from _lib.mail import send_email, shipping_label
from _lib.shop import text_field
from _lib.web import JsonHandler

PAISE_PER_ITEM = 1000
MAX_ITEMS, MAX_PHOTOS, MAX_PHOTO = 50, 3, 400_000
PHOTO = re.compile(r"data:image/jpeg;base64,[A-Za-z0-9+/]+=*")


class handler(JsonHandler):
    def get(self, query):
        with transaction() as db:
            user = require_user(self, db)
            rows = db.all(
                """SELECT b.id AS reference, b.quantity, b.credits, b.created, COALESCE(s.status, 'Approved') AS status
                   FROM buybacks b LEFT JOIN buyback_status s ON s.buyback_id = b.id
                   WHERE b.user_id = ? ORDER BY b.created DESC, b.id""",
                user["id"],
            )
        return {"buybacks": [{**row, "credits": row["credits"] / 100} for row in rows]}

    def post(self, data):
        quantity, photos = data.get("quantity"), data.get("photos", [])
        if type(quantity) is not int or not 1 <= quantity <= MAX_ITEMS:
            raise ValueError(f"Enter 1 to {MAX_ITEMS} items")
        if not isinstance(photos, list) or len(photos) > MAX_PHOTOS:
            raise ValueError(f"Add up to {MAX_PHOTOS} photos")
        if any(not isinstance(p, str) or len(p) > MAX_PHOTO or not PHOTO.fullmatch(p) for p in photos):
            raise ValueError("A photo could not be read")
        description = text_field(data, "description", 1000)
        reference, credits = "BB-" + secrets.token_hex(4).upper(), quantity * PAISE_PER_ITEM
        with transaction() as db:
            user = require_user(self, db)
            db.run(
                "INSERT INTO buybacks VALUES (?, ?, ?, ?, ?, ?, ?)",
                reference, user["id"], quantity, description, json.dumps(photos), credits, int(time.time()),
            )
            # Credits are added when the owner approves the clothes (api/admin.py)
            db.run("INSERT INTO buyback_status VALUES (?, 'Pending')", reference)
        label = shipping_label(reference, user["name"], quantity)
        send_email(
            user["email"], f"Buy-Back request {reference}",
            [
                f"Hi {user['name']},",
                f"We received your request for {quantity} items. "
                f"₹{credits // 100} will be added to your account after we receive and check them.",
                "Print the attached label and fix it to your parcel." if label
                else "We will send your shipping label in another email.",
            ],
            attachment=label,
        )
        return {"reference": reference, "credits": credits / 100}
