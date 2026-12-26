"""Python function: sign in with Google or Facebook. GET /api/oauth?provider=google"""
import hmac
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib.accounts import add_user, make_cookie, mark_verified, start_session
from _lib.db import transaction
from _lib.services import features, fetch_profile, sign_in_address
from _lib.web import ApiError, JsonHandler, Redirect

STATE = "fs_oauth"


class handler(JsonHandler):
    """Google and Facebook send people back to this same address with a one-time code."""

    def get(self, query):
        redirect = f"{self.site_url()}/api/oauth"
        provider = query.get("provider")
        if provider:
            if provider not in ("google", "facebook") or not features()[provider]:
                raise Redirect("/?login_error=setup")
            state = f"{provider}.{secrets.token_urlsafe(24)}"
            self.set_cookies.append(make_cookie(STATE, state, 600))
            raise Redirect(sign_in_address(provider, redirect, state))

        expected = self.cookie(STATE)
        self.set_cookies.append(make_cookie(STATE, "", 0))
        if not expected or not hmac.compare_digest(expected.encode(), query.get("state", "").encode()):
            raise Redirect("/?login_error=failed")
        if not query.get("code"):  # the person pressed Cancel
            raise Redirect("/?login_error=cancelled")
        provider = expected.split(".")[0]
        try:
            subject, name, email, verified = fetch_profile(provider, query["code"], redirect)
        except (ApiError, KeyError):
            raise Redirect("/?login_error=failed") from None

        with transaction() as db:
            known = db.one(
                "SELECT user_id FROM social_logins WHERE provider = ? AND subject = ?", provider, subject
            )
            user_id = known and known["user_id"]
            if not user_id and email:
                email = email.strip().lower()
                user_id = add_user(db, (name or email.split("@")[0])[:80], email, secrets.token_urlsafe(32))
                if user_id:
                    db.run("INSERT INTO social_logins VALUES (?, ?, ?)", provider, subject, user_id)
                    if verified:
                        mark_verified(db, user_id)
            if user_id:
                start_session(self, db, user_id)
        if not user_id:
            # Never join accounts just because the email matches: that would let
            # someone who signed up with another person's address into their account
            raise Redirect("/?login_error=" + ("exists" if email else "noemail"))
        raise Redirect("/")
