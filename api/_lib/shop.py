"""Shop rules: search, sizes, discount codes and the final bill."""
import math
import re
from decimal import ROUND_HALF_UP, Decimal

DISCOUNT_CODES = {"PARTY20": 20, "SNEAKER15": 15, "ECO25": 25, "FASHION10": 10}
SIZES = ("XS", "S", "M", "L", "XL", "XXL")


FILLER = set(
    "a an and any are clothe clothing find for from get i in item items looking me my of on or outfit "
    "please product products rs inr rupees rupee search show some something the to want wear with".split()
)
ECO = {"eco", "friendly", "sustainable", "organic"}
GENDER = {"man": "Men", "men": "Men", "male": "Men", "woman": "Women", "women": "Women", "lady": "Women", "ladie": "Women", "female": "Women"}
SAME = {
    "jacket": {"parka", "coat", "blazer", "bomber"},
    "sneaker": {"shoe"},
    "shoe": {"sneaker"},
    "tshirt": {"tee"},
    "trouser": {"pant", "chino", "jean"},
    "pant": {"chino", "jean"},
}
NUMBER = r"(\d+(?:\.\d+)?)\s*(k\b)?"


def _words(text):
    """Lower-case words without plural endings: 'Dresses' -> 'dress'."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("t-shirt", "tshirt").replace("'s", ""))
    out = []
    for word in words:
        if word.endswith("sses"):
            word = word[:-2]
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        out.append(word)
    return out


def _price_limits(text):
    """Reads 'under 2000', 'above 1k', 'between 1000 and 3000'. Returns (low, high, other text)."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text.lower()).replace("₹", " ")
    text = re.sub(r"\b(?:rs\.?|inr)\s*(?=\d)", " ", text)
    amount = lambda number, kilo: float(number) * (1000 if kilo else 1)
    found = re.search(rf"\bbetween\s+{NUMBER}\s*(?:and|to|-)\s*{NUMBER}", text)
    if found:
        limits = sorted((amount(found[1], found[2]), amount(found[3], found[4])))
        return limits[0], limits[1], text.replace(found[0], " ")
    low, high = 0, math.inf
    found = re.search(rf"\b(?:under|below|less than|within|upto|up to)\s+{NUMBER}", text)
    if found:
        high, text = amount(found[1], found[2]), text.replace(found[0], " ")
    found = re.search(rf"\b(?:above|over|more than)\s+{NUMBER}", text)
    if found:
        low, text = amount(found[1], found[2]), text.replace(found[0], " ")
    return low, high, text


def search_products(products, query):
    """Ids of matching products. Understands plain text and spoken sentences."""
    text = query.lower().strip()
    direct = [
        p["id"]
        for p in products
        if text in p["name"].lower() or text in p["category"].lower()
    ]
    if direct:
        return direct

    low, high, rest = _price_limits(text)
    wanted = [w for w in _words(rest) if w not in FILLER]
    eco = any(w in ECO for w in wanted)
    gender = next((GENDER[w] for w in wanted if w in GENDER), None)
    wanted = [w for w in wanted if w not in ECO and w not in GENDER]
    if not (wanted or eco or gender or low or high < math.inf):
        return []

    scores = {}
    for p in products:
        if not low <= p["price"] <= high or (eco and not p.get("isEco")):
            continue
        if gender and p["category"] != gender:
            continue
        have = _words(p["name"] + " " + p["category"])
        scores[p["id"]] = sum(
            any(h.startswith(w) or h in SAME.get(w, ()) for h in have) for w in wanted
        )
    best = max(scores.values(), default=0)
    if wanted and not best:
        return []
    return [product_id for product_id, score in scores.items() if score == best]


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


def clean_cart(products, items, allow_empty=False):
    """Checked copy of a cart: known products, sizes and quantities only."""
    known = {p["id"] for p in products}
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError("Invalid cart")
    if not items and not allow_empty:
        raise ValueError("Your cart is empty")
    cart = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid cart item")
        product_id, quantity, size = item.get("id"), item.get("quantity"), item.get("size")
        if type(product_id) is not int or product_id not in known:
            raise ValueError("Unknown product")
        if type(quantity) is not int or not 1 <= quantity <= 99:
            raise ValueError("Quantity must be 1 to 99")
        if size not in SIZES:
            raise ValueError("Unknown size")
        cart.append({"id": product_id, "size": size, "quantity": quantity})
    return cart


def make_bill(products, cart, code="", credits=0):
    """Bill in paise from catalogue prices, never prices sent by the browser."""
    prices = {p["id"]: int(Decimal(str(p["price"])) * 100) for p in products}
    subtotal = sum(prices[item["id"]] * item["quantity"] for item in cart)
    percentage = check_discount(code)["percentage"]
    discount = int((Decimal(subtotal) * percentage / 100).quantize(Decimal(1), ROUND_HALF_UP))
    credits_used = min(credits, subtotal - discount)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "credits_used": credits_used,
        "total": subtotal - discount - credits_used,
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
