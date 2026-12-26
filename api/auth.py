"""Python function: accounts. POST /api/auth {"action": "signup" | "login" | "logout", ...}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import check_login, sign_out, sign_up, start_session
from _lib.db import transaction
from _lib.web import ApiError, JsonHandler


class handler(JsonHandler):
    def post(self, data):
        action = data.get("action")
        with transaction() as db:
            if action == "signup":
                sign_up(self, db, data)
            elif action == "login":
                user_id = check_login(db, data)
                if user_id:
                    start_session(self, db, user_id)
            elif action == "logout":
                sign_out(self, db)
            else:
                raise ValueError("Unknown action")
        if action == "login" and not user_id:  # raised here so the failed try is saved
            raise ApiError(401, "Wrong email or password")
        return {"ok": True}
