"""Runs the real API. Uses a temporary SQLite file, or Postgres if DATABASE_URL is set."""
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stand_in import StandIn

ROOT = Path(__file__).resolve().parent.parent
ADDRESS = {"name": "Test", "phone": "9876543210", "line": "1 Ring Road", "city": "Rajkot", "pincode": "360001"}


OWNER = f"owner-{secrets.token_hex(4)}@example.com"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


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
            reply = OPENER.open(request, timeout=20)
        except urllib.error.HTTPError as error:
            reply = error
        with reply:
            cookies = reply.headers.get_all("Set-Cookie") or []
            jar = dict(c.split("=", 1) for c in self.cookie.split("; ") if c)
            jar.update(c.split(";")[0].split("=", 1) for c in cookies)
            self.cookie = "; ".join(f"{k}={v}" for k, v in jar.items())
            self.location = reply.headers.get("Location")
            return reply.status, json.loads(reply.read())


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        cls.folder = tempfile.TemporaryDirectory()
        cls.outside = StandIn()
        cls.log = open(Path(cls.folder.name) / "log.txt", "w+", encoding="utf-8")
        cls.server = subprocess.Popen(
            [sys.executable, str(ROOT / "dev/python_api.py"), str(port)],
            env={
                **os.environ, "SHOP_DB": str(Path(cls.folder.name) / "test.db"), "PYTHONIOENCODING": "utf-8",
                "SHOP_TEST_SERVICES": cls.outside.url, "OWNER_EMAIL": OWNER,
                "GOOGLE_CLIENT_ID": "g", "GOOGLE_CLIENT_SECRET": "test-secret",
                "FACEBOOK_APP_ID": "f", "FACEBOOK_APP_SECRET": "test-secret",
                "RAZORPAY_KEY_ID": "rzp_test_1", "RAZORPAY_KEY_SECRET": "test-secret",
                "SMTP_USER": "", "SMTP_PASSWORD": "",
            },
            stdout=cls.log,
        )
        for _ in range(100):
            if "ready" in cls.read_log():
                break
            time.sleep(0.1)
        cls.base = f"http://127.0.0.1:{port}"
        cls.owner = cls.new_shopper(OWNER)
        cls.owner.call("auth", {"action": "verify", "token": cls.link("verify", OWNER)})

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait()
        cls.log.close()
        cls.outside.close()
        cls.folder.cleanup()

    @classmethod
    def read_log(cls):
        return Path(cls.log.name).read_text(encoding="utf-8")

    @classmethod
    def link(cls, kind, email):
        """The one-time code in the newest email of this kind."""
        return re.findall(rf"EMAIL to {re.escape(email)} ---(?:(?!--- END).)*\?{kind}=([\w-]+)", cls.read_log(), re.S)[-1]

    @classmethod
    def new_shopper(cls, email=None):
        shopper = Shopper(cls.base)
        shopper.email = email or f"{secrets.token_hex(6)}@example.com"
        status, reply = shopper.call(
            "auth", {"action": "signup", "name": "Asha Patel", "email": shopper.email, "password": "correct-horse"}
        )
        assert status == 200, reply
        return shopper

    def shopper(self):
        return self.new_shopper()

    def with_credits(self):
        shopper = self.shopper()
        sold = shopper.call("buyback", {"quantity": 5, "description": "shirts", "photos": []})[1]
        self.assertEqual(shopper.call("account")[1]["credits"], 0)
        self.assertEqual(self.owner.call("admin", {"action": "approve", "id": sold["reference"]})[0], 200)
        self.assertEqual(self.owner.call("admin", {"action": "approve", "id": sold["reference"]})[0], 409)
        self.assertEqual(shopper.call("account")[1]["credits"], 50)
        self.assertEqual(shopper.call("buyback")[1]["buybacks"][0]["status"], "Approved")
        return shopper

    def order(self, shopper, **changes):
        return shopper.call("orders", {
            "action": "place", "key": secrets.token_hex(4), "code": "", "useCredits": False, "address": ADDRESS,
            "items": [{"id": 8, "size": "M", "quantity": 1}], **changes,
        })[1]

    def google(self, shopper, person, provider="google"):
        shopper.call(f"oauth?provider={provider}")
        state = re.search(r"state=([^&]+)", shopper.location)[1]
        self.outside.people["code1"] = person
        shopper.call(f"oauth?code=code1&state={state}")
        return shopper.location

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
        asha, other = self.with_credits(), self.shopper()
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
        self.assertEqual(other.call("orders", cancel)[0], 404)
        self.assertEqual(other.call("orders")[1]["orders"], [])
        self.assertEqual(asha.call("orders", cancel)[1]["credits"], 50)
        self.assertEqual(asha.call("orders", cancel)[0], 409)
        self.assertEqual(asha.call("orders")[1]["orders"][0]["status"], "Cancelled")

    def test_credits_cannot_be_spent_twice(self):
        asha = self.with_credits()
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

    def test_friend_email(self):
        asha = self.shopper()
        token = asha.call("friends", {"action": "create", "productId": 2})[1]["token"]
        invite = {"action": "invite", "token": token, "email": "riya@example.com"}
        self.assertEqual(asha.call("friends", invite)[0], 403)
        asha.call("auth", {"action": "verify", "token": self.link("verify", asha.email)})
        self.assertEqual([asha.call("friends", invite)[0] for _ in range(6)], [200] * 5 + [429])
        self.assertEqual(self.link("vote", "riya@example.com"), token)

    def test_password_reset(self):
        asha, thief = self.shopper(), Shopper(self.base)
        old_cookie = asha.cookie
        self.assertEqual(thief.call("auth", {"action": "forgot", "email": "nobody@example.com"})[0], 200)
        self.assertEqual(asha.call("auth", {"action": "forgot", "email": asha.email})[0], 200)
        self.assertEqual(asha.call("auth", {"action": "forgot", "email": asha.email})[0], 429)
        token = self.link("reset", asha.email)
        self.assertEqual(thief.call("auth", {"action": "verify", "token": token})[0], 400)
        reset = {"action": "reset", "token": token, "password": "new-password"}
        self.assertEqual(asha.call("auth", reset)[0], 200)
        self.assertEqual(asha.call("auth", reset)[0], 400)
        self.assertTrue(asha.call("account")[1]["user"]["verified"])
        asha.cookie = old_cookie
        self.assertIsNone(asha.call("account")[1]["user"])
        login = {"action": "login", "email": asha.email}
        self.assertEqual(asha.call("auth", {**login, "password": "correct-horse"})[0], 401)
        self.assertEqual(asha.call("auth", {**login, "password": "new-password"})[0], 200)

    def test_social_login(self):
        email = f"{secrets.token_hex(6)}@example.com"
        person = {"sub": email, "name": "Meera Shah", "email": email, "email_verified": True}
        first, again = Shopper(self.base), Shopper(self.base)
        self.assertEqual(self.google(first, person), "/")
        self.assertEqual(self.google(again, person), "/")
        self.assertEqual(again.call("account")[1]["user"], {
            "name": "Meera Shah", "email": email, "verified": True, "isOwner": False,
        })
        # Same email through Facebook must not open the Google account
        other = Shopper(self.base)
        location = self.google(other, {"id": "fb1", "name": "X", "email": email}, "facebook")
        self.assertEqual(location, "/?login_error=exists")
        self.assertIsNone(other.call("account")[1]["user"])
        self.assertEqual(self.google(other, {"id": "fb2", "name": "X"}, "facebook"), "/?login_error=noemail")

    def test_social_login_needs_matching_state(self):
        guest = Shopper(self.base)
        self.outside.people["stolen"] = {"sub": "s", "email": "s@example.com", "email_verified": True}
        guest.call("oauth?code=stolen&state=google.fake")
        self.assertEqual(guest.location, "/?login_error=failed")

    def test_owner_must_own_the_address(self):
        self.assertTrue(self.owner.call("account")[1]["user"]["isOwner"])
        asha = self.shopper()
        self.assertEqual(asha.call("admin")[0], 403)
        self.assertEqual(asha.call("admin", {"action": "advance", "id": "x"})[0], 403)
        self.assertEqual(Shopper(self.base).call("admin")[0], 401)

    def test_owner_moves_order(self):
        asha = self.shopper()
        order_id = self.order(asha)["order"]["id"]
        self.assertIn(f"New order {order_id}", self.read_log())
        for status in ("Packed", "Shipped", "Delivered"):
            reply = self.owner.call("admin", {"action": "advance", "id": order_id})[1]
            self.assertEqual(next(o for o in reply["orders"] if o["id"] == order_id)["status"], status)
            self.assertEqual(asha.call("orders", {"action": "cancel", "id": order_id})[0], 409)
        self.assertEqual(self.owner.call("admin", {"action": "advance", "id": order_id})[0], 409)
        self.assertIn(f"Order delivered: {order_id}", self.read_log())

    def test_reviews(self):
        asha, other = self.shopper(), self.shopper()
        review = {"productId": 8, "rating": 4, "comment": "Soft cotton"}
        self.assertEqual(asha.call("reviews", review)[0], 403)
        self.order(asha)
        self.assertEqual(asha.call("reviews", {**review, "rating": 6})[0], 400)
        self.assertEqual(asha.call("reviews", review)[0], 200)
        asha.call("reviews", {**review, "rating": 5})
        seen = other.call("reviews?productId=8")[1]
        mine = [r for r in asha.call("reviews?productId=8")[1]["reviews"] if r["mine"]]
        self.assertEqual([(r["name"], r["rating"], r["comment"]) for r in mine], [("Asha P.", 5, "Soft cotton")])
        self.assertFalse(seen["canReview"])
        self.owner.call("admin", {"action": "delete-review", "id": mine[0]["id"]})
        self.assertEqual([r for r in asha.call("reviews?productId=8")[1]["reviews"] if r["mine"]], [])

    def pending(self, shopper):
        order = self.order(shopper, payment="online")["order"]
        self.assertEqual(order["status"], "Payment Pending")
        paying = shopper.call("orders", {"action": "pay", "id": order["id"]})[1]["checkout"]
        self.assertEqual(paying["amount"], 79999)
        again = shopper.call("orders", {"action": "pay", "id": order["id"]})[1]["checkout"]
        self.assertEqual(paying, again)
        return order["id"], paying["order_id"]

    def test_online_payment(self):
        asha = self.shopper()
        order_id, provider_id = self.pending(asha)
        confirm = {"action": "confirm", "id": order_id}
        # Saying "I paid" is not enough, and neither is a smaller payment
        self.assertEqual(asha.call("orders", confirm)[1]["order"]["status"], "Payment Pending")
        self.outside.pay(provider_id, amount=100)
        self.assertEqual(asha.call("orders", confirm)[1]["order"]["status"], "Payment Pending")
        self.outside.pay(provider_id, "authorized")
        with ThreadPoolExecutor(4) as pool:
            replies = list(pool.map(lambda _: asha.call("orders", confirm)[1]["order"], range(4)))
        final = asha.call("orders", confirm)[1]["order"]
        self.assertEqual((final["status"], final["paymentStatus"]), ("Placed", "paid"), replies)
        self.assertEqual(self.read_log().count(f"Order placed: {order_id}"), 1)
        self.assertEqual(asha.call("orders", {"action": "cancel", "id": order_id})[1]["order"]["paymentStatus"], "refunded")
        self.assertEqual(len([r for r in self.outside.refunds if provider_id in r]), 1)

    def test_paid_but_browser_closed(self):
        asha = self.shopper()
        order_id, provider_id = self.pending(asha)
        self.outside.pay(provider_id)
        self.assertEqual(asha.call("orders")[1]["orders"][0]["status"], "Placed")

    def test_paid_after_cancelling_is_refunded(self):
        asha = self.shopper()
        order_id, provider_id = self.pending(asha)
        self.assertEqual(asha.call("orders", {"action": "cancel", "id": order_id})[1]["order"]["status"], "Cancelled")
        self.outside.pay(provider_id)
        self.outside.refund_works = False
        try:
            order = asha.call("orders", {"action": "confirm", "id": order_id})[1]["order"]
        finally:
            self.outside.refund_works = True
        self.assertEqual((order["status"], order["paymentStatus"]), ("Cancelled", "refund_failed"))
        self.owner.call("admin", {"action": "retry-refund", "id": order_id})
        self.assertEqual(asha.call("orders")[1]["orders"][0]["paymentStatus"], "refunded")


if __name__ == "__main__":
    unittest.main()
