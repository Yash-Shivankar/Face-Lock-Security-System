"""Encryption of face templates at rest and signing helpers."""
import base64
import hashlib

from cryptography.fernet import Fernet
from django.conf import settings


def _fernet() -> Fernet:
    key = settings.FACELOCK["TEMPLATE_KEY"]
    if not key:
        # Dev fallback: derive a stable key from SECRET_KEY. Set FACELOCK_TEMPLATE_KEY in production.
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest()).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_bytes(raw: bytes) -> bytes:
    return _fernet().encrypt(raw)


def decrypt_bytes(token: bytes) -> bytes:
    return _fernet().decrypt(bytes(token))
