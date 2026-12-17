"""Builds and checks signed tokens (RS256)."""
import time

import jwt
from django.conf import settings

from apps.oidc.utils import keys


def _issuer() -> str:
    return settings.FACELOCK_OIDC["ISSUER"]


def _sign(claims: dict) -> str:
    return jwt.encode(claims, keys.private_pem(), algorithm="RS256", headers={"kid": keys.public_jwk()["kid"]})


def id_token(code_row) -> str:
    now = int(time.time())
    m, app = code_row.member, code_row.application
    claims = {
        "iss": _issuer(), "sub": str(m.public_id), "aud": app.client_id, "iat": now,
        "exp": now + settings.FACELOCK_OIDC["ID_TOKEN_TTL"], "auth_time": int(code_row.auth_time.timestamp()),
        "acr": code_row.trust, "amr": code_row.amr,
        "name": m.full_name, "member_no": m.member_no,
        "org": app.organization.slug, "org_name": app.organization.name,
    }
    if "email" in code_row.scope.split() and m.email:
        claims["email"] = m.email
    if code_row.nonce:
        claims["nonce"] = code_row.nonce
    return _sign(claims)


def access_token(code_row) -> tuple[str, int]:
    now = int(time.time())
    ttl = settings.FACELOCK_OIDC["ACCESS_TOKEN_TTL"]
    claims = {
        "iss": _issuer(), "sub": str(code_row.member.public_id), "aud": code_row.application.client_id,
        "iat": now, "exp": now + ttl, "scope": code_row.scope, "acr": code_row.trust, "token_use": "access",
    }
    return _sign(claims), ttl


def decode_access_token(token: str) -> dict | None:
    try:
        claims = jwt.decode(token, keys.public_pem(), algorithms=["RS256"], issuer=_issuer(),
                            options={"verify_aud": False, "require": ["exp", "sub", "aud"]})
    except jwt.PyJWTError:
        return None
    return claims if claims.get("token_use") == "access" else None
