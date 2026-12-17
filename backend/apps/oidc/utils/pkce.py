import base64
import hashlib
import hmac


def s256(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")


def verify(code_challenge: str, code_verifier: str | None) -> bool:
    if not code_challenge:
        return True  # PKCE not used for this code (confidential client with secret)
    if not code_verifier or not 43 <= len(code_verifier) <= 128:
        return False
    return hmac.compare_digest(code_challenge, s256(code_verifier))
