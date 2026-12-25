"""Small helpers shared by the Python functions."""
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path

PRODUCTS_FILE = Path(__file__).resolve().parents[2] / "data" / "products.json"
PRODUCTS = json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
MAX_BODY = 50_000


class JsonHandler(BaseHTTPRequestHandler):
    """Each function sets `run(data)`. A ValueError becomes a 400 reply."""

    def run(self, data):
        raise NotImplementedError

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise ValueError("request is too large")
            data = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("body must be a JSON object")
            status, reply = 200, self.run(data)
        except ValueError as error:
            status, reply = 400, {"error": str(error)}
        payload = json.dumps(reply, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
