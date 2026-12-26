"""Request handling shared by the Python functions."""
import json
import sys
import traceback
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from .db import DatabaseMissing

PRODUCTS_FILE = Path(__file__).resolve().parents[2] / "data" / "products.json"
PRODUCTS = json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
PRODUCTS_BY_ID = {p["id"]: p for p in PRODUCTS}
MAX_BODY = 1_500_000


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class JsonHandler(BaseHTTPRequestHandler):
    """Functions define get(query) and/or post(data). A ValueError becomes a 400 reply."""

    def get(self, query):
        raise ApiError(405, "Method not allowed")

    def post(self, data):
        raise ApiError(405, "Method not allowed")

    def cookie(self, name):
        try:
            found = SimpleCookie(self.headers.get("Cookie", "")).get(name)
        except CookieError:
            return ""
        return found.value if found else ""

    def _body(self):
        # Other websites cannot send JSON with a visitor's cookie, so insist on it
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            raise ApiError(415, "Send JSON")
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ApiError(413, "Request is too large")
        data = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("Body must be a JSON object")
        return data

    def _answer(self, work):
        self.set_cookie = None
        try:
            status, reply = 200, work()
        except ApiError as error:
            status, reply = error.status, {"error": str(error)}
        except ValueError as error:
            status, reply = 400, {"error": str(error)}
        except DatabaseMissing:
            status, reply = 503, {"error": "Database is not connected. Add DATABASE_URL in Vercel."}
        except Exception:
            traceback.print_exc(file=sys.stderr)
            status, reply = 500, {"error": "Something went wrong. Please try again."}
        payload = json.dumps(reply, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if self.set_cookie and status == 200:
            self.send_header("Set-Cookie", self.set_cookie)
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass  # Vercel already logs every request

    def do_GET(self):
        self._answer(lambda: self.get(dict(parse_qsl(urlsplit(self.path).query))))

    def do_POST(self):
        self._answer(lambda: self.post(self._body()))
