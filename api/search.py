"""Python function: product search. POST /api/search {"query": "..."}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.shop import search_products, text_field
from _lib.web import PRODUCTS, JsonHandler


class handler(JsonHandler):
    def post(self, data):
        return {"ids": search_products(PRODUCTS, text_field(data, "query"))}
