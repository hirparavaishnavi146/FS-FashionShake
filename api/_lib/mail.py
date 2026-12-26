"""Emails, sent through any SMTP account (Gmail by default)."""
import smtplib
import sys
import traceback
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

from .services import env, ready


def email_ready():
    # On your own computer, emails are printed in the terminal instead
    return ready("SMTP_USER", "SMTP_PASSWORD") or not env("VERCEL")


def send_email(to, subject, lines, button=None, attachment=None):
    """Never raises: a mail problem must not undo an order. Returns True when sent."""
    try:
        text = "\n\n".join(lines + ([f"{button[0]}: {button[1]}"] if button else []) + ["Fashion Shake"])
        if not ready("SMTP_USER", "SMTP_PASSWORD"):
            if env("VERCEL"):
                return False
            print(f"\n--- EMAIL to {to} ---\n{subject}\n\n{text}\n--- END ---\n", flush=True)
            return True
        message = EmailMessage()
        message["From"] = formataddr(("Fashion Shake", env("SMTP_USER")))
        message["To"] = to
        message["Subject"] = " ".join(subject.split())
        message.set_content(text)
        body = "".join(f"<p>{escape(line).replace(chr(10), '<br>')}</p>" for line in lines)
        if button:
            body += (
                f'<p><a href="{escape(button[1])}" style="display:inline-block;padding:12px 24px;'
                f'background:#9333ea;color:#ffffff;border-radius:8px;text-decoration:none">{escape(button[0])}</a></p>'
            )
        message.add_alternative(
            '<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;color:#222222">'
            f'<h2 style="color:#9333ea">FASHION SHAKE</h2>{body}</div>', subtype="html",
        )
        if attachment:
            message.add_attachment(attachment[1], subtype="html", filename=attachment[0])
        host, port = env("SMTP_HOST") or "smtp.gmail.com", int(env("SMTP_PORT") or 465)
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
        with server:
            if port != 465 and not env("SMTP_NO_TLS"):
                server.starttls()
            # Google shows app passwords with spaces; they are not part of it
            password = env("SMTP_PASSWORD")
            server.login(env("SMTP_USER"), password.replace(" ", "") if host == "smtp.gmail.com" else password)
            server.send_message(message)
        return True
    except Exception:
        traceback.print_exc(file=sys.stderr)
        return False


def rupees(paise):
    return f"₹{paise / 100:,.2f}"


def shipping_label(reference, name, quantity):
    """A printable label for a Buy-Back parcel, or None until SHOP_ADDRESS is set."""
    address = env("SHOP_ADDRESS")
    if not address:
        return None
    page = f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>{escape(reference)}</title>
<body style="font-family:Arial,sans-serif"><div style="border:2px solid #000;padding:24px;max-width:420px">
<h2>FASHION SHAKE BUY-BACK</h2><p><b>To:</b><br>{escape(address).replace(chr(10), "<br>")}</p>
<p><b>From:</b> {escape(name)}</p><p><b>Items:</b> {quantity}</p>
<p style="font-size:28px;letter-spacing:3px"><b>{escape(reference)}</b></p></div></body></html>"""
    return f"label-{reference}.html", page
