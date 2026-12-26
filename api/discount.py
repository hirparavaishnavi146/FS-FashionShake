"""Python function: discount codes. POST /api/discount {"code": "..."}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.shop import check_discount, text_field
from _lib.web import JsonHandler


class handler(JsonHandler):
    def post(self, data):
        return check_discount(text_field(data, "code"))
