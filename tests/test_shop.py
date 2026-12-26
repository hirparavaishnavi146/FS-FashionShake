import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from _lib.shop import check_discount, clean_cart, make_bill, recommend_size, search_products
from _lib.web import PRODUCTS


class ShopTests(unittest.TestCase):
    def test_search(self):
        self.assertEqual(search_products(PRODUCTS, "HOODIE"), [6])
        self.assertEqual(len(search_products(PRODUCTS, "")), 30)

    def test_size(self):
        cases = [(155, 50, "S"), (165, 65, "M"), (175, 80, "L"), (160, 59, "M"), (185, 60, "XL")]
        for height, weight, size in cases:
            self.assertEqual(recommend_size(height, weight), size)

    def test_discount(self):
        self.assertEqual(check_discount("eco25")["percentage"], 25)
        self.assertFalse(check_discount("NOPE")["valid"])

    def test_spoken_search(self):
        names = {p["id"]: p["name"] for p in PRODUCTS}
        cases = {
            "Show me black party dresses under ₹2000": {"Elegant Black Party Dress"},
            "Find blue denim jeans for men": {"Premium Denim Jeans", "Ripped Jeans Blue"},
            "Looking for white sneakers": {"Sport Sneakers White"},
            "women under 1,300": {"Yoga Pants Black", "Sports Bra Pink"},
            "zzz": set(),
        }
        for query, expected in cases.items():
            self.assertEqual({names[i] for i in search_products(PRODUCTS, query)}, expected, query)
        eco = search_products(PRODUCTS, "eco friendly clothes")
        self.assertEqual(eco, [p["id"] for p in PRODUCTS if p.get("isEco")])

    def test_bill(self):
        cart = clean_cart(PRODUCTS, [{"id": 8, "size": "M", "quantity": 2}])
        bill = make_bill(PRODUCTS, cart, "ECO25", 10000)
        self.assertEqual(bill, {"subtotal": 159998, "discount": 40000, "credits_used": 10000, "total": 109998})
        self.assertEqual(make_bill(PRODUCTS, cart, "", 9999999)["total"], 0)

    def test_bad_cart(self):
        good = {"id": 1, "size": "M", "quantity": 1}
        for items in (None, [], ["x"], [{**good, "id": 999}], [{**good, "quantity": -1}], [{**good, "size": "?"}]):
            with self.assertRaises(ValueError):
                clean_cart(PRODUCTS, items)

if __name__ == "__main__":
    unittest.main()
