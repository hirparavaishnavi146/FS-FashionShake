"""Runs the real API. Uses a temporary SQLite file, or Postgres if DATABASE_URL is set."""
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDRESS = {"name": "Test", "phone": "9876543210", "line": "1 Ring Road", "city": "Rajkot", "pincode": "360001"}


class Shopper:
    def __init__(self, base):
        self.base, self.cookie = base, ""

    def call(self, path, body=None, content_type="application/json"):
        request = urllib.request.Request(
            f"{self.base}/api/{path}",
            None if body is None else json.dumps(body).encode(),
            {"Content-Type": content_type, "Cookie": self.cookie},
        )
        try:
            reply = urllib.request.urlopen(request, timeout=20)
        except urllib.error.HTTPError as error:
            reply = error
        with reply:
            if reply.headers.get("Set-Cookie"):
                self.cookie = reply.headers["Set-Cookie"].split(";")[0]
            return reply.status, json.loads(reply.read())


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        cls.folder = tempfile.TemporaryDirectory()
        cls.server = subprocess.Popen(
            [sys.executable, str(ROOT / "dev/python_api.py"), str(port)],
            env={**os.environ, "SHOP_DB": str(Path(cls.folder.name) / "test.db")},
            stdout=subprocess.PIPE,
        )
        cls.server.stdout.readline()
        cls.base = f"http://127.0.0.1:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait()
        cls.server.stdout.close()
        cls.folder.cleanup()

    def shopper(self):
        shopper = Shopper(self.base)
        shopper.email = f"{secrets.token_hex(6)}@example.com"
        status, _ = shopper.call(
            "auth", {"action": "signup", "name": "Asha Patel", "email": shopper.email, "password": "correct-horse"}
        )
        self.assertEqual(status, 200)
        return shopper

    def test_account(self):
        asha = self.shopper()
        self.assertEqual(asha.call("account")[1]["user"]["name"], "Asha Patel")
        again = {"action": "signup", "name": "X", "email": asha.email.upper(), "password": "12345678"}
        self.assertEqual(asha.call("auth", again)[0], 409)
        cart = [{"id": 1, "size": "L", "quantity": 2}]
        self.assertEqual(asha.call("account", {"cart": cart, "favorites": [3, 1]})[0], 200)
        old_cookie = asha.cookie
        asha.call("auth", {"action": "logout"})
        asha.cookie = old_cookie
        self.assertIsNone(asha.call("account")[1]["user"])

        login = {"action": "login", "email": asha.email, "password": "correct-horse"}
        self.assertEqual(asha.call("auth", login)[0], 200)
        saved = asha.call("account")[1]
        self.assertEqual((saved["cart"], saved["favorites"]), (cart, [1, 3]))

    def test_wrong_password_is_limited(self):
        asha = self.shopper()
        login = {"action": "login", "email": asha.email, "password": "wrong"}
        self.assertEqual([asha.call("auth", login)[0] for _ in range(9)], [401] * 8 + [429])

    def test_needs_sign_in_and_json(self):
        guest = Shopper(self.base)
        self.assertEqual(guest.call("orders")[0], 401)
        self.assertEqual(guest.call("buyback", {"quantity": 1})[0], 401)
        self.assertEqual(guest.call("auth", {"action": "logout"}, "text/plain")[0], 415)

    def test_order_with_credits(self):
        asha, other = self.shopper(), self.shopper()
        status, sold = asha.call("buyback", {"quantity": 5, "description": "shirts", "photos": []})
        self.assertEqual((status, sold["credits"]), (200, 50))
        order = {
            "action": "place", "key": "k1", "code": "eco25", "useCredits": True, "address": ADDRESS,
            "items": [{"id": 8, "size": "M", "quantity": 2, "price": 1}],
        }
        self.assertEqual(asha.call("orders", {**order, "address": {**ADDRESS, "phone": "12"}})[0], 400)
        # The same request sent several times at once makes one order
        with ThreadPoolExecutor(6) as pool:
            replies = list(pool.map(lambda _: asha.call("orders", order), range(6)))
        self.assertEqual({status for status, _ in replies}, {200})
        self.assertEqual(len({reply["order"]["id"] for _, reply in replies}), 1)
        placed = replies[0][1]["order"]
        self.assertEqual((placed["total"], placed["creditsUsed"], placed["code"]), (1149.98, 50, "ECO25"))
        self.assertEqual(asha.call("account")[1]["credits"], 0)

        cancel = {"action": "cancel", "id": placed["id"]}
        self.assertEqual(other.call("orders", cancel)[0], 409)
        self.assertEqual(other.call("orders")[1]["orders"], [])
        self.assertEqual(asha.call("orders", cancel)[1]["credits"], 50)
        self.assertEqual(asha.call("orders", cancel)[0], 409)
        self.assertEqual(asha.call("orders")[1]["orders"][0]["status"], "Cancelled")

    def test_credits_cannot_be_spent_twice(self):
        asha = self.shopper()
        asha.call("buyback", {"quantity": 5})
        place = lambda n: asha.call("orders", {
            "action": "place", "key": f"k{n}", "code": "", "useCredits": True, "address": ADDRESS,
            "items": [{"id": 8, "size": "M", "quantity": 1}],
        })
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(place, range(6)))
        orders = asha.call("orders")[1]["orders"]
        self.assertEqual(sum(o["creditsUsed"] for o in orders), 50)
        self.assertEqual(asha.call("account")[1]["credits"], 0)

    def test_buyback_limits(self):
        asha = self.shopper()
        for body in ({"quantity": 0}, {"quantity": 51}, {"quantity": 1, "photos": ["javascript:x"]}):
            self.assertEqual(asha.call("buyback", body)[0], 400)

    def test_friend_votes(self):
        asha, friend = self.shopper(), Shopper(self.base)
        review = asha.call("friends", {"action": "create", "productId": 2})[1]
        self.assertEqual(asha.call("friends", {"action": "create", "productId": 2})[1]["token"], review["token"])
        vote = {"action": "vote", "token": review["token"], "name": "Riya", "vote": "yes", "comment": "Nice"}
        self.assertEqual(friend.call("friends", vote)[0], 200)
        seen = friend.call(f"friends?token={review['token']}")[1]
        self.assertEqual((seen["owner"], seen["productId"]), ("Asha", 2))
        self.assertEqual(seen["votes"], [{"name": "Riya", "vote": "yes", "comment": "Nice"}])
        self.assertEqual(friend.call("friends?token=nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
