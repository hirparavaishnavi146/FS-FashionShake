"""Database access: Postgres when DATABASE_URL is set, else a local SQLite file."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

LOCAL_FILE = Path(__file__).resolve().parents[2] / ".data" / "shop.db"

TABLES = [
    """CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL, credits BIGINT NOT NULL DEFAULT 0,
        cart TEXT NOT NULL DEFAULT '[]', favorites TEXT NOT NULL DEFAULT '[]',
        created BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS login_failures (email TEXT NOT NULL, at BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS orders (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), request_key TEXT NOT NULL,
        items TEXT NOT NULL, address TEXT NOT NULL, code TEXT NOT NULL,
        subtotal BIGINT NOT NULL, discount BIGINT NOT NULL, credits_used BIGINT NOT NULL,
        total BIGINT NOT NULL, payment TEXT NOT NULL, status TEXT NOT NULL, created BIGINT NOT NULL,
        UNIQUE (user_id, request_key))""",
    """CREATE TABLE IF NOT EXISTS buybacks (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), quantity INTEGER NOT NULL,
        description TEXT NOT NULL, photos TEXT NOT NULL, credits BIGINT NOT NULL, created BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS reviews (
        token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), product_id INTEGER NOT NULL,
        created BIGINT NOT NULL, UNIQUE (user_id, product_id))""",
    """CREATE TABLE IF NOT EXISTS votes (
        id TEXT PRIMARY KEY, review TEXT NOT NULL REFERENCES reviews(token), name TEXT NOT NULL,
        vote TEXT NOT NULL, comment TEXT NOT NULL, created BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS social_logins (
        provider TEXT NOT NULL, subject TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users(id),
        PRIMARY KEY (provider, subject))""",
    """CREATE TABLE IF NOT EXISTS verified_users (user_id TEXT PRIMARY KEY REFERENCES users(id))""",
    """CREATE TABLE IF NOT EXISTS email_links (
        token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), kind TEXT NOT NULL,
        created BIGINT NOT NULL, expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS invites (user_id TEXT NOT NULL REFERENCES users(id), at BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS payments (
        order_id TEXT PRIMARY KEY REFERENCES orders(id), provider_order TEXT NOT NULL,
        payment_id TEXT NOT NULL DEFAULT '', status TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS buyback_status (
        buyback_id TEXT PRIMARY KEY REFERENCES buybacks(id), status TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS product_reviews (
        id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id), product_id INTEGER NOT NULL,
        rating INTEGER NOT NULL, comment TEXT NOT NULL, created BIGINT NOT NULL,
        UNIQUE (user_id, product_id))""",
]

_ready = set()


class DatabaseMissing(Exception):
    pass


class Database:
    def __init__(self, connection, mark):
        self.connection, self.mark = connection, mark

    def run(self, sql, *values):
        """Run a statement; returns the number of rows changed."""
        return self.connection.execute(sql.replace("?", self.mark), values).rowcount

    def all(self, sql, *values):
        cursor = self.connection.execute(sql.replace("?", self.mark), values)
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def one(self, sql, *values):
        rows = self.all(sql, *values)
        return rows[0] if rows else None


def _connect():
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if url:
        import psycopg

        # prepare_threshold=None keeps it safe behind connection poolers
        return psycopg.connect(url, prepare_threshold=None, connect_timeout=10), "%s", url
    if os.environ.get("VERCEL"):
        raise DatabaseMissing
    path = Path(os.environ.get("SHOP_DB") or LOCAL_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path, timeout=10), "?", str(path)


@contextmanager
def transaction():
    """Everything inside is saved together, or not at all if it fails."""
    connection, mark, name = _connect()
    try:
        db = Database(connection, mark)
        if name not in _ready:
            if mark == "%s":  # two functions may start at the same moment
                db.run("SELECT pg_advisory_xact_lock(726401)")
            for table in TABLES:
                db.run(table)
            connection.commit()
            _ready.add(name)
        yield db
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()
