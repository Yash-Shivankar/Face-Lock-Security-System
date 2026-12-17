"""RSA signing key for ID/access tokens, published as a JWKS so apps can verify tokens offline.

Production: set FACELOCK_OIDC_PRIVATE_KEY_FILE to a PEM you manage. Development: a key is generated
once into backend/keys/ (git-ignored).
"""
import base64
import hashlib
import threading
from functools import lru_cache

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings

_lock = threading.Lock()


def _b64(n: int) -> str:
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


@lru_cache(maxsize=1)
def private_key():
    path = settings.FACELOCK_OIDC["PRIVATE_KEY_FILE"]
    with _lock:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            path.write_bytes(key.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
            ))
        return serialization.load_pem_private_key(path.read_bytes(), password=None)


@lru_cache(maxsize=1)
def public_jwk() -> dict:
    nums = private_key().public_key().public_numbers()
    n, e = _b64(nums.n), _b64(nums.e)
    kid = hashlib.sha256(f"{e}.{n}".encode()).hexdigest()[:16]
    return {"kty": "RSA", "use": "sig", "alg": "RS256", "kid": kid, "n": n, "e": e}


def private_pem() -> bytes:
    return private_key().private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )


def public_pem() -> bytes:
    return private_key().public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
