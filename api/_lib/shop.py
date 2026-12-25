"""Shop rules: search, sizes, discount codes and the final bill."""
import math
from decimal import ROUND_HALF_UP, Decimal

DISCOUNT_CODES = {"PARTY20": 20, "SNEAKER15": 15, "ECO25": 25, "FASHION10": 10}
PAISE = Decimal("0.01")


def search_products(products, query):
    """Ids of products whose name or category contains the query."""
    text = query.lower()
    return [
        p["id"]
        for p in products
        if text in p["name"].lower() or text in p["category"].lower()
    ]


def recommend_size(height, weight):
    if height < 160 and weight < 60:
        return "S"
    if height < 170 and weight < 70:
        return "M"
    if height < 180 and weight < 85:
        return "L"
    return "XL"


def check_discount(code):
    code = code.upper()
    percentage = DISCOUNT_CODES.get(code, 0)
    return {"valid": percentage > 0, "code": code, "percentage": percentage}


def make_bill(products, items, code="", credits=0):
    """Work out the bill from catalogue prices, never prices sent by the browser."""
    prices = {p["id"]: Decimal(str(p["price"])) for p in products}
    if not isinstance(items, list) or not items:
        raise ValueError("cart is empty")

    subtotal = Decimal(0)
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("invalid cart item")
        product_id, quantity = item.get("id"), item.get("quantity")
        if type(product_id) is not int or product_id not in prices:
            raise ValueError("unknown product")
        if type(quantity) is not int or quantity < 1:
            raise ValueError("invalid quantity")
        subtotal += prices[product_id] * quantity

    discount = subtotal * check_discount(code)["percentage"] / 100
    discount = discount.quantize(PAISE, ROUND_HALF_UP)
    credits_used = min(Decimal(str(credits)), subtotal - discount)
    return {
        "subtotal": float(subtotal),
        "discount": float(discount),
        "creditsUsed": float(credits_used),
        "total": float(subtotal - discount - credits_used),
    }


def text_field(data, name, limit=200):
    value = data.get(name, "")
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"{name} must be text of up to {limit} characters")
    return value


def number_field(data, name, default=None):
    value = data.get(name, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a positive number")
    return value
