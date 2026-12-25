"""Python function: final bill. POST /api/checkout {"items": [...], "code": "", "credits": 0}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.shop import make_bill, number_field, text_field
from _lib.web import PRODUCTS, JsonHandler


class handler(JsonHandler):
    def run(self, data):
        return make_bill(
            PRODUCTS,
            data.get("items"),
            text_field(data, "code"),
            number_field(data, "credits", 0),
        )
