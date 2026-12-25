import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from _lib.shop import check_discount, make_bill, recommend_size, search_products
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

    def test_bill(self):
        bill = make_bill(PRODUCTS, [{"id": 8, "quantity": 2}], "ECO25", 100)
        self.assertEqual(bill, {"subtotal": 1599.98, "discount": 400.0, "creditsUsed": 100.0, "total": 1099.98})

    def test_credits_never_exceed_bill(self):
        self.assertEqual(make_bill(PRODUCTS, [{"id": 8, "quantity": 1}], "", 5000)["total"], 0)

    def test_bad_cart(self):
        for items in (None, [], [{"id": 999, "quantity": 1}], [{"id": 1, "quantity": -1}], ["x"]):
            with self.assertRaises(ValueError):
                make_bill(PRODUCTS, items)


if __name__ == "__main__":
    unittest.main()
