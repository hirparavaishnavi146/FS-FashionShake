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


def make_cookie(name, value, seconds):
    secure = "; Secure" if os.environ.get("VERCEL") else ""
    return f"{name}={value}; Path=/; Max-Age={seconds}; HttpOnly; SameSite=Lax{secure}"


def _email(data):
    email = text_field(data, "email").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address")
    return email


def start_session(request, db, user_id):
    token, now = secrets.token_urlsafe(32), int(time.time())
    db.run("DELETE FROM sessions WHERE expires < ?", now)
    db.run("INSERT INTO sessions VALUES (?, ?, ?)", _digest(token), user_id, now + SESSION_SECONDS)
    request.set_cookies.append(make_cookie(COOKIE, token, SESSION_SECONDS))


def new_password(data):
    password = text_field(data, "password")
    if len(password) < 8:
        raise ValueError("Password must have at least 8 characters")
    return password


def add_user(db, name, email, password):
    """Returns the new user's id, or None if the email is taken."""
    user_id = secrets.token_hex(12)
    added = db.run(
        "INSERT INTO users (id, name, email, password, created) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
        user_id, name, email, hash_password(password), int(time.time()),
    )
    return user_id if added else None


def sign_up(request, db, data):
    name, email = text_field(data, "name", 80).strip(), _email(data)
    password = new_password(data)
    if not name:
        raise ValueError("Enter your full name")
    user_id = add_user(db, name, email, password)
    if not user_id:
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
    request.set_cookies.append(make_cookie(COOKIE, "", 0))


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


# Email links: confirm an address, or choose a new password

LINK_SECONDS = {"verify": 3 * 24 * 3600, "reset": 3600}


def make_email_link(db, user_id, kind):
    """A one-time token to put in an email. Only its digest is stored."""
    now = int(time.time())
    db.run("DELETE FROM email_links WHERE expires < ?", now)
    recent = db.one(
        "SELECT COUNT(*) AS n, MAX(created) AS last FROM email_links WHERE user_id = ? AND kind = ? AND created > ?",
        user_id, kind, now - 3600,
    )
    if recent["n"] >= 5 or (recent["last"] or 0) > now - 30:
        raise ApiError(429, "An email was just sent. Please wait a little before asking again.")
    token = secrets.token_urlsafe(32)
    db.run(
        "INSERT INTO email_links VALUES (?, ?, ?, ?, ?)",
        _digest(token), user_id, kind, now, now + LINK_SECONDS[kind],
    )
    return token


def use_email_link(db, token, kind):
    row = db.one(
        "SELECT user_id FROM email_links WHERE token = ? AND kind = ? AND expires > ?",
        _digest(token), kind, int(time.time()),
    )
    if not row or not db.run("DELETE FROM email_links WHERE token = ?", _digest(token)):
        raise ApiError(400, "This link has expired or was already used. Please ask for a new one.")
    mark_verified(db, row["user_id"])
    return row["user_id"]


def mark_verified(db, user_id):
    db.run("INSERT INTO verified_users VALUES (?) ON CONFLICT DO NOTHING", user_id)


def is_verified(db, user_id):
    return db.one("SELECT 1 AS yes FROM verified_users WHERE user_id = ?", user_id) is not None


def find_by_email(db, data):
    return db.one("SELECT id, name, email FROM users WHERE email = ?", _email(data))


def reset_password(request, db, data):
    password = new_password(data)
    user_id = use_email_link(db, text_field(data, "token"), "reset")
    db.run("UPDATE users SET password = ? WHERE id = ?", hash_password(password), user_id)
    db.run("DELETE FROM sessions WHERE user_id = ?", user_id)
    db.run("DELETE FROM email_links WHERE user_id = ?", user_id)
    db.run("DELETE FROM login_failures WHERE email = (SELECT email FROM users WHERE id = ?)", user_id)
    start_session(request, db, user_id)


# The shop owner

def owner_emails():
    return {e.strip().lower() for e in os.environ.get("OWNER_EMAIL", "").split(",") if e.strip()}


def is_owner(db, user):
    # The address must be confirmed, or anyone could sign up with it first
    return user["email"] in owner_emails() and is_verified(db, user["id"])


def require_owner(request, db):
    user = require_user(request, db)
    if not is_owner(db, user):
        raise ApiError(403, "Only the shop owner can open this")
    return user
