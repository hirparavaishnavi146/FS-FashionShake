"""Python function: sell old clothes for credits. POST /api/buyback {"quantity", "description", "photos"}"""
import json
import re
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import require_user
from _lib.db import transaction
from _lib.shop import text_field
from _lib.web import JsonHandler

PAISE_PER_ITEM = 1000
MAX_ITEMS, MAX_PHOTOS, MAX_PHOTO = 50, 3, 400_000
PHOTO = re.compile(r"data:image/jpeg;base64,[A-Za-z0-9+/]+=*")


class handler(JsonHandler):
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
            db.run("UPDATE users SET credits = credits + ? WHERE id = ?", credits, user["id"])
            left = db.one("SELECT credits FROM users WHERE id = ?", user["id"])["credits"]
        return {"reference": reference, "added": credits / 100, "credits": left / 100}
