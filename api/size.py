"""Python function: size finder. POST /api/size {"height": cm, "weight": kg}"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.shop import number_field, recommend_size
from _lib.web import JsonHandler


class handler(JsonHandler):
    def post(self, data):
        height = number_field(data, "height")
        weight = number_field(data, "weight")
        return {"size": recommend_size(height, weight)}
