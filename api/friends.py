"""Python function: friend votes. GET /api/friends?token=, POST {"action": "create" | "vote", ...}"""
import re
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import is_verified, require_user
from _lib.db import transaction
from _lib.mail import email_ready, send_email
from _lib.shop import text_field
from _lib.web import PRODUCTS_BY_ID, ApiError, JsonHandler

MAX_VOTES, INVITES_A_DAY = 100, 5


def show(db, token):
    review = db.one(
        "SELECT r.product_id, u.name FROM reviews r JOIN users u ON u.id = r.user_id WHERE r.token = ?", token
    )
    if not review:
        raise ApiError(404, "This voting link does not exist")
    votes = db.all("SELECT name, vote, comment FROM votes WHERE review = ? ORDER BY created, id", token)
    return {
        "token": token,
        "productId": review["product_id"],
        "owner": review["name"].split()[0],
        "votes": votes,
    }


class handler(JsonHandler):
    """Anyone holding the secret link can see and vote; only its owner can create it."""

    def get(self, query):
        with transaction() as db:
            return show(db, query.get("token", ""))

    def post(self, data):
        if data.get("action") == "invite":
            return self.invite(data)
        with transaction() as db:
            if data.get("action") == "create":
                return self.create(db, data.get("productId"))
            if data.get("action") == "vote":
                return self.vote(db, data)
        raise ValueError("Unknown action")

    def create(self, db, product_id):
        user = require_user(self, db)
        if type(product_id) is not int or product_id not in PRODUCTS_BY_ID:
            raise ValueError("Unknown product")
        db.run(
            "INSERT INTO reviews VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
            secrets.token_urlsafe(12), user["id"], product_id, int(time.time()),
        )
        row = db.one("SELECT token FROM reviews WHERE user_id = ? AND product_id = ?", user["id"], product_id)
        return show(db, row["token"])

    def vote(self, db, data):
        token, name = text_field(data, "token"), text_field(data, "name", 60).strip()
        comment, vote = text_field(data, "comment", 300).strip(), data.get("vote")
        if not name:
            raise ValueError("Enter your name")
        if vote not in ("yes", "no"):
            raise ValueError("Choose Yes or No")
        if len(show(db, token)["votes"]) >= MAX_VOTES:
            raise ApiError(409, "Voting is full for this product")
        db.run(
            "INSERT INTO votes VALUES (?, ?, ?, ?, ?, ?)",
            secrets.token_hex(12), token, name, vote, comment, int(time.time()),
        )
        return show(db, token)

    def invite(self, data):
        token, email = text_field(data, "token"), text_field(data, "email").strip()
        if not re.fullmatch(r"[^@\s,;<>]+@[^@\s,;<>]+\.[^@\s,;<>]+", email):
            raise ValueError("Enter a valid email address")
        now = int(time.time())
        with transaction() as db:
            user = require_user(self, db)
            row = db.one("SELECT product_id FROM reviews WHERE token = ? AND user_id = ?", token, user["id"])
            if not row:
                raise ApiError(404, "This voting link does not exist")
            # Limits stop the shop's mailbox being used for spam
            if not email_ready() or not is_verified(db, user["id"]):
                raise ApiError(403, "Confirm your email first")
            db.run("DELETE FROM invites WHERE at < ?", now - 24 * 3600)
            if db.one("SELECT COUNT(*) AS n FROM invites WHERE user_id = ?", user["id"])["n"] >= INVITES_A_DAY:
                raise ApiError(429, "You can email 5 friends a day. Copy the link to share it with more.")
            db.run("INSERT INTO invites VALUES (?, ?)", user["id"], now)
        product = PRODUCTS_BY_ID[row["product_id"]]
        sent = send_email(
            email, "Your friend wants your opinion",
            [f"{user['email']} is thinking of buying: {product['name']}.", "Vote Yes or No. You do not need an account."],
            ("Vote Now", f"{self.site_url()}/?vote={token}"),
        )
        if not sent:
            raise ApiError(502, "The email could not be sent. Copy the link instead.")
        return {"ok": True}
