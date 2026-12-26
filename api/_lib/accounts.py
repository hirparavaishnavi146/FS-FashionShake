"""Sign up, sign in and sessions."""
import hashlib
import hmac
import os
import re
import secrets
import time

from .shop import text_field
from .web import ApiError

COOKIE = "fs_session"
SESSION_SECONDS = 30 * 24 * 3600
MAX_FAILURES, FAILURE_WINDOW = 8, 15 * 60


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{key.hex()}"


def password_matches(password, stored):
    return hmac.compare_digest(hash_password(password, bytes.fromhex(stored.split(":")[0])), stored)


NO_USER = hash_password("no such user")


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _cookie(value, seconds):
    secure = "; Secure" if os.environ.get("VERCEL") else ""
    return f"{COOKIE}={value}; Path=/; Max-Age={seconds}; HttpOnly; SameSite=Lax{secure}"


def _email(data):
    email = text_field(data, "email").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address")
    return email


def start_session(request, db, user_id):
    token, now = secrets.token_urlsafe(32), int(time.time())
    db.run("DELETE FROM sessions WHERE expires < ?", now)
    db.run("INSERT INTO sessions VALUES (?, ?, ?)", _digest(token), user_id, now + SESSION_SECONDS)
    request.set_cookie = _cookie(token, SESSION_SECONDS)


def sign_up(request, db, data):
    name, email = text_field(data, "name", 80).strip(), _email(data)
    password = text_field(data, "password")
    if not name:
        raise ValueError("Enter your full name")
    if len(password) < 8:
        raise ValueError("Password must have at least 8 characters")
    user_id = secrets.token_hex(12)
    added = db.run(
        "INSERT INTO users (id, name, email, password, created) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
        user_id, name, email, hash_password(password), int(time.time()),
    )
    if not added:
        raise ApiError(409, "An account with this email already exists. Please sign in.")
    start_session(request, db, user_id)
    return user_id


def check_login(db, data):
    """Returns the user id, or None after noting a failed try."""
    email, password = _email(data), text_field(data, "password")
    now = int(time.time())
    db.run("DELETE FROM login_failures WHERE at < ?", now - FAILURE_WINDOW)
    if db.one("SELECT COUNT(*) AS n FROM login_failures WHERE email = ?", email)["n"] >= MAX_FAILURES:
        raise ApiError(429, "Too many tries. Please wait 15 minutes.")
    user = db.one("SELECT id, password FROM users WHERE email = ?", email)
    if not password_matches(password, user["password"] if user else NO_USER) or not user:
        db.run("INSERT INTO login_failures VALUES (?, ?)", email, now)
        return None
    db.run("DELETE FROM login_failures WHERE email = ?", email)
    return user["id"]


def sign_out(request, db):
    db.run("DELETE FROM sessions WHERE token = ?", _digest(request.cookie(COOKIE)))
    request.set_cookie = _cookie("", 0)


def find_user(request, db):
    token = request.cookie(COOKIE)
    return token and db.one(
        "SELECT u.* FROM users u JOIN sessions s ON s.user_id = u.id WHERE s.token = ? AND s.expires > ?",
        _digest(token), int(time.time()),
    )


def require_user(request, db):
    user = find_user(request, db)
    if not user:
        raise ApiError(401, "Please sign in")
    return user
