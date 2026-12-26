"""Order rules shared by the shopper's and the owner's functions."""
import json
import time

from .accounts import owner_emails
from .db import transaction
from .mail import rupees, send_email
from .services import razorpay
from .web import ApiError

PENDING = "Payment Pending"
STEPS = ["Placed", "Packed", "Shipped", "Delivered"]


def show_order(order, payment=None):
    return {
        "id": order["id"],
        "items": json.loads(order["items"]),
        "address": json.loads(order["address"]),
        "code": order["code"],
        "subtotal": order["subtotal"] / 100,
        "discount": order["discount"] / 100,
        "creditsUsed": order["credits_used"] / 100,
        "total": order["total"] / 100,
        "payment": order["payment"],
        "paymentStatus": payment["status"] if payment else "",
        "status": order["status"],
        "created": order["created"],
    }


def show_orders(db, rows):
    payments = {}
    if rows:
        marks = ", ".join("?" for _ in rows)
        found = db.all(f"SELECT * FROM payments WHERE order_id IN ({marks})", *[r["id"] for r in rows])
        payments = {p["order_id"]: p for p in found}
    return [show_order(row, payments.get(row["id"])) for row in rows]


def load_order(order_id):
    with transaction() as db:
        order = db.one(
            "SELECT o.*, u.email, u.name AS customer FROM orders o JOIN users u ON u.id = o.user_id WHERE o.id = ?",
            order_id,
        )
        return order, db.one("SELECT * FROM payments WHERE order_id = ?", order_id)


def email_order(order_id, subject, first_line, tell_owner=False):
    order, _ = load_order(order_id)
    items = "\n".join(
        f"{i['name']} (Size {i['size']}) x {i['quantity']}" for i in json.loads(order["items"])
    )
    lines = [first_line, items, f"Total: {rupees(order['total'])} ({order['payment']})"]
    send_email(order["email"], f"{subject}: {order_id}", [f"Hi {order['customer']},"] + lines)
    if tell_owner:
        address = json.loads(order["address"])
        place = "\n".join(address[k] for k in ("name", "phone", "line", "city", "pincode"))
        for owner in owner_emails():
            send_email(owner, f"New order {order_id}", lines[1:] + ["Deliver to:\n" + place])


def order_placed(order_id):
    email_order(order_id, "Order placed", "Thank you for your order! We will pack it soon.", tell_owner=True)


def start_payment(order_id):
    """Creates the Razorpay order once and returns its id."""
    order, payment = load_order(order_id)
    if not payment:
        created = razorpay("orders", {"amount": order["total"], "currency": "INR", "receipt": order_id})
        with transaction() as db:
            db.run(
                "INSERT INTO payments (order_id, provider_order, status) VALUES (?, ?, 'created') ON CONFLICT DO NOTHING",
                order_id, created["id"],
            )
        order, payment = load_order(order_id)
    return payment["provider_order"]


def settle(order_id):
    """Asks Razorpay what really happened, then updates the order. Safe to repeat.

    The browser is never trusted here: only Razorpay's own answer marks an order as paid.
    """
    order, payment = load_order(order_id)
    if not payment:
        return
    if payment["status"] == "created":
        tries = razorpay(f"orders/{payment['provider_order']}/payments").get("items", [])
        good = [t for t in tries if t["amount"] == order["total"] and t["currency"] == "INR"]
        paid = next((t for t in good if t["status"] == "captured"), None)
        held = next((t for t in good if t["status"] == "authorized"), None)
        if not paid and held:
            paid = razorpay(f"payments/{held['id']}/capture", {"amount": order["total"], "currency": "INR"})
        if not paid:
            return
        with transaction() as db:
            placed = db.run(
                "UPDATE payments SET status = 'paid', payment_id = ? WHERE order_id = ? AND status = 'created'",
                paid["id"], order_id,
            ) and db.run("UPDATE orders SET status = 'Placed' WHERE id = ? AND status = ?", order_id, PENDING)
        if placed:
            order_placed(order_id)
        order, payment = load_order(order_id)
    if order["status"] == "Cancelled" and payment["status"] in ("paid", "refund_failed"):
        refund(order_id, payment["payment_id"])


def refund(order_id, payment_id):
    with transaction() as db:
        mine = db.run(
            "UPDATE payments SET status = 'refunding' WHERE order_id = ? AND status IN ('paid', 'refund_failed')",
            order_id,
        )
    if not mine:
        return
    try:
        razorpay(f"payments/{payment_id}/refund", {})
        result = "refunded"
    except ApiError:
        result = "refund_failed"  # the owner page shows it with a Retry button
    with transaction() as db:
        db.run("UPDATE payments SET status = ? WHERE order_id = ?", result, order_id)


def settle_quietly(order_ids):
    for order_id in order_ids:
        try:
            settle(order_id)
        except ApiError:
            pass  # Razorpay is unreachable: the order simply stays pending


def cancel_order(order_id, allowed):
    """Cancels, gives credits back and refunds an online payment."""
    settle(order_id)  # it may have been paid a moment ago
    marks = ", ".join("?" for _ in allowed)
    with transaction() as db:
        changed = db.run(
            f"UPDATE orders SET status = 'Cancelled' WHERE id = ? AND status IN ({marks})", order_id, *allowed
        )
        if not changed:
            raise ApiError(409, "This order cannot be cancelled")
        order = db.one("SELECT * FROM orders WHERE id = ?", order_id)
        db.run("UPDATE users SET credits = credits + ? WHERE id = ?", order["credits_used"], order["user_id"])
    settle_quietly([order_id])
    email_order(order_id, "Order cancelled", "Your order was cancelled. Any online payment will be refunded.")


def recent_pending(db, user_id=None):
    """A few unfinished online orders from the last 3 days, to check again."""
    where, values = ("AND o.user_id = ?", [user_id]) if user_id else ("", [])
    rows = db.all(
        f"""SELECT o.id FROM orders o JOIN payments p ON p.order_id = o.id
            WHERE o.status = ? AND p.status = 'created' AND o.created > ? {where}
            ORDER BY o.created DESC LIMIT 5""",
        PENDING, int(time.time()) - 3 * 24 * 3600, *values,
    )
    return [row["id"] for row in rows]
