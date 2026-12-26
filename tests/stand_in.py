"""Pretends to be Google, Facebook and Razorpay, so tests need no real accounts."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs


class StandIn:
    def __init__(self):
        self.people, self.orders, self.refunds, self.refund_works = {}, {}, [], True
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.answer(None)

            def do_POST(self):
                self.answer(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())

            def answer(self, body):
                status, reply = outer.reply(self.path.split("?")[0].strip("/"), body, self.headers)
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(reply).encode())

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def reply(self, path, body, headers):
        if path.endswith(("googleapis.com/token", "oauth/access_token")):
            form = parse_qs(body)
            if form["client_secret"] != ["test-secret"] or form["code"][0] not in self.people:
                return 400, {"error": "bad code"}
            return 200, {"access_token": form["code"][0]}
        if path.endswith(("v1/userinfo", "v25.0/me")):
            return 200, self.people[headers["Authorization"].split()[1]]

        parts = path.split("/")[2:]  # after api.razorpay.com/v1
        if parts == ["orders"]:
            order = {"id": f"order_{len(self.orders) + 1}", "payments": [], **json.loads(body)}
            self.orders[order["id"]] = order
            return 200, order
        if parts[0] == "orders" and parts[2] == "payments":
            return 200, {"items": self.orders[parts[1]]["payments"]}
        payment = next(p for o in self.orders.values() for p in o["payments"] if p["id"] == parts[1])
        if parts[2] == "capture":
            payment["status"] = "captured"
            return 200, payment
        if not self.refund_works:
            return 500, {}
        self.refunds.append(payment["id"])
        return 200, {"id": "rfnd_1"}

    def pay(self, order_id, status="captured", amount=None):
        order = self.orders[order_id]
        order["payments"].append({
            "id": f"pay_{order_id}_{len(order['payments'])}", "status": status,
            "amount": amount or order["amount"], "currency": "INR",
        })
