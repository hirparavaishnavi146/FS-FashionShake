"""Outside services: Google, Facebook and Razorpay. Keys come from environment variables."""
import base64
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlencode

from .web import ApiError


def env(name):
    return os.environ.get(name, "").strip()


def ready(*names):
    return all(env(name) for name in names)


def features():
    """Which optional services have their keys set."""
    from .mail import email_ready

    return {
        "google": ready("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"),
        "facebook": ready("FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET"),
        "email": email_ready(),
        "online": ready("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET"),
    }


def _url(address):
    """Automatic tests send these calls to a stand-in server; never on Vercel."""
    stand_in = env("SHOP_TEST_SERVICES")
    if stand_in and not env("VERCEL"):
        return stand_in + "/" + address.split("://", 1)[1]
    return address


def call(address, form=None, body=None, headers=None):
    data, headers = None, dict(headers or {})
    if form is not None:
        data = urlencode(form).encode()
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(_url(address), data, headers)
    try:
        with urllib.request.urlopen(request, timeout=15) as reply:
            return json.loads(reply.read())
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        # Log the reason for the owner, without any keys
        detail = error.read(300).decode("utf-8", "replace") if isinstance(error, urllib.error.HTTPError) else error
        print("Service call failed:", address.split("?")[0], detail, flush=True)
        raise ApiError(502, "The outside service did not answer. Please try again.") from None


# Sign in with Google or Facebook

def sign_in_address(provider, redirect, state):
    if provider == "google":
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
            "client_id": env("GOOGLE_CLIENT_ID"), "redirect_uri": redirect, "response_type": "code",
            "scope": "openid email profile", "state": state, "prompt": "select_account",
        })
    return "https://www.facebook.com/v25.0/dialog/oauth?" + urlencode({
        "client_id": env("FACEBOOK_APP_ID"), "redirect_uri": redirect, "response_type": "code",
        "scope": "public_profile,email", "state": state,
    })


def fetch_profile(provider, code, redirect):
    """Swaps the one-time code for the person's id, name and email."""
    if provider == "google":
        token = call("https://oauth2.googleapis.com/token", form={
            "client_id": env("GOOGLE_CLIENT_ID"), "client_secret": env("GOOGLE_CLIENT_SECRET"),
            "code": code, "redirect_uri": redirect, "grant_type": "authorization_code",
        })
        person = call(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {token['access_token']}"},
        )
        return person["sub"], person.get("name"), person.get("email"), person.get("email_verified") is True
    token = call("https://graph.facebook.com/v25.0/oauth/access_token", form={
        "client_id": env("FACEBOOK_APP_ID"), "client_secret": env("FACEBOOK_APP_SECRET"),
        "code": code, "redirect_uri": redirect,
    })
    person = call(
        "https://graph.facebook.com/v25.0/me?fields=id,name,email",
        headers={"Authorization": f"Bearer {token['access_token']}"},
    )
    return person["id"], person.get("name"), person.get("email"), False


# Razorpay. Amounts are in paise.

def razorpay(path, body=None):
    keys = f"{env('RAZORPAY_KEY_ID')}:{env('RAZORPAY_KEY_SECRET')}".encode()
    return call(
        f"https://api.razorpay.com/v1/{path}",
        body=body,
        headers={"Authorization": "Basic " + base64.b64encode(keys).decode()},
    )
