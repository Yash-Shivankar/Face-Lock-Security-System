"""Compact signed QR payload: FL1.<member_id>.<jti hex>.<expiry unix>.<signature>.

The signature (HMAC-SHA256 of the first four fields) means a QR cannot be forged or edited
without the server secret, unlike the original project where the QR held just a plain ID number.
"""
import base64
import hashlib
import hmac
import time

from django.conf import settings

PREFIX = "FL1"


def _sig(payload: str) -> str:
    mac = hmac.new(settings.SECRET_KEY.encode(), payload.encode(), hashlib.sha256).digest()[:16]
    return base64.urlsafe_b64encode(mac).decode().rstrip("=")


def make_token(member_id: int, jti_hex: str, expires_at_unix: int) -> str:
    payload = f"{PREFIX}.{member_id}.{jti_hex}.{expires_at_unix}"
    return f"{payload}.{_sig(payload)}"


def parse_token(token: str) -> tuple[int, str] | None:
    """Return (member_id, jti_hex) if the token is well-formed, correctly signed and unexpired, else None."""
    try:
        prefix, member_id, jti_hex, exp, sig = token.strip().split(".")
        if prefix != PREFIX:
            return None
        payload = f"{prefix}.{member_id}.{jti_hex}.{exp}"
        if not hmac.compare_digest(sig, _sig(payload)):
            return None
        if int(exp) < int(time.time()):
            return None
        return int(member_id), jti_hex
    except (ValueError, AttributeError):
        return None
