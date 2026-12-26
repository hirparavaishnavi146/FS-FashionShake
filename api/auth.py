"""Python function: accounts. POST /api/auth {"action": "signup" | "login" | "logout" | "forgot" | ...}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import (
    check_login,
    find_by_email,
    is_verified,
    make_email_link,
    require_user,
    reset_password,
    sign_out,
    sign_up,
    start_session,
    use_email_link,
)
from _lib.db import transaction
from _lib.mail import email_ready, send_email
from _lib.shop import text_field
from _lib.web import ApiError, JsonHandler


class handler(JsonHandler):
    def post(self, data):
        actions = {
            "signup": self.signup,
            "login": self.login,
            "logout": self.logout,
            "forgot": self.forgot,
            "reset": self.reset,
            "send-verification": self.send_verification,
            "verify": self.verify,
        }
        action = data.get("action")
        if not isinstance(action, str) or action not in actions:
            raise ValueError("Unknown action")
        actions[action](data)
        return {"ok": True}

    def signup(self, data):
        with transaction() as db:
            user_id = sign_up(self, db, data)
            user = db.one("SELECT name, email FROM users WHERE id = ?", user_id)
            token = make_email_link(db, user_id, "verify")
        self.email_verification(user, token)

    def login(self, data):
        with transaction() as db:
            user_id = check_login(db, data)
            if user_id:
                start_session(self, db, user_id)
        if not user_id:  # raised here so the failed try is saved
            raise ApiError(401, "Wrong email or password")

    def logout(self, data):
        with transaction() as db:
            sign_out(self, db)

    def forgot(self, data):
        if not email_ready():
            raise ApiError(503, "Password reset is not set up yet")
        with transaction() as db:
            user = find_by_email(db, data)
            token = user and make_email_link(db, user["id"], "reset")
        if user:
            send_email(
                user["email"], "Choose a new password",
                [f"Hi {user['name']},", "Use this link within 1 hour. If you did not ask for it, ignore this email."],
                ("Choose New Password", f"{self.site_url()}/?reset={token}"),
            )

    def reset(self, data):
        with transaction() as db:
            reset_password(self, db, data)

    def send_verification(self, data):
        if not email_ready():
            raise ApiError(503, "Email is not set up yet")
        with transaction() as db:
            user = require_user(self, db)
            if is_verified(db, user["id"]):
                return
            token = make_email_link(db, user["id"], "verify")
        self.email_verification(user, token)

    def verify(self, data):
        with transaction() as db:
            use_email_link(db, text_field(data, "token"), "verify")

    def email_verification(self, user, token):
        send_email(
            user["email"], "Welcome to Fashion Shake",
            [f"Hi {user['name']},", "Please confirm that this is your email address."],
            ("Confirm Email", f"{self.site_url()}/?verify={token}"),
        )
