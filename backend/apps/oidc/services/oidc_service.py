"""'Sign in with FaceLock': OpenID Connect authorization-code flow (with PKCE) where the login is a
face / ID-card check instead of a password.

Flow:
 1. The app sends the browser to /oidc/authorize?client_id=..&redirect_uri=..&state=..&nonce=..&code_challenge=..
 2. FaceLock shows its sign-in screen, runs the check for the app's organization, and on success
    redirects back to the app with a one-time code (valid 60 s).
 3. The app's server exchanges the code at /oidc/token for a signed ID token + access token.

Security choices: exact redirect-URI match, PKCE required for browser-only apps, one-time codes
stored only as hashes, signed RS256 tokens verifiable with the published JWKS, every attempt logged.
Step-up: an app can request acr_values=high to demand card + live face for a sensitive action;
every authorize requires a fresh scan, so there is no stale session to reuse.
"""
import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone

from apps.applications.repositories import application_repository as app_repo
from apps.applications.services import application_service as app_svc
from apps.applications.utils.secrets import secret_matches
from apps.members.models import Member
from apps.oidc.repositories import code_repository
from apps.oidc.services import token_service
from apps.oidc.utils import pkce
from apps.verification.services import liveness_service, verification_service

SUPPORTED_SCOPES = {"openid", "profile", "email"}
AMR = {"both": ["face", "card", "liveness"], "face": ["face", "liveness"], "card": ["card"]}


class OidcError(Exception):
    def __init__(self, error: str, description: str, status: int = 400):
        super().__init__(description)
        self.error, self.description, self.status = error, description, status

    def as_dict(self):
        return {"error": self.error, "error_description": self.description}


# ---------------------------------------------------------------- authorize
def validate_request(params) -> dict:
    """Check an authorize request. Never redirect anywhere before the client and redirect URI are verified."""
    app = app_repo.get_active_by_client_id(params.get("client_id", ""))
    if not app:
        raise OidcError("invalid_client", "Unknown or disabled application")
    redirect_uri = params.get("redirect_uri") or (app.redirect_uris[0] if len(app.redirect_uris) == 1 else "")
    if redirect_uri not in app.redirect_uris:
        raise OidcError("invalid_request", "redirect_uri is not registered for this application")
    if params.get("response_type", "code") != "code":
        raise OidcError("unsupported_response_type", "Only response_type=code is supported")
    scopes = set(params.get("scope", "openid").split())
    if "openid" not in scopes:
        raise OidcError("invalid_scope", "scope must include openid")
    challenge, method = params.get("code_challenge", ""), params.get("code_challenge_method", "S256")
    if challenge and method != "S256":
        raise OidcError("invalid_request", "Only code_challenge_method=S256 is supported")
    if not app.is_confidential and not challenge:
        raise OidcError("invalid_request", "PKCE (code_challenge) is required for public applications")
    requested = params.get("acr_values", "").split()
    required = app.min_trust
    for acr in requested:
        if acr in app_svc.TRUST_ORDER and app_svc.TRUST_ORDER[acr] > app_svc.TRUST_ORDER[required]:
            required = acr
    return {
        "app": app, "redirect_uri": redirect_uri, "scope": " ".join(sorted(scopes & SUPPORTED_SCOPES)),
        "state": params.get("state", ""), "nonce": params.get("nonce", ""), "code_challenge": challenge,
        "required_trust": required, "mode": _mode_for(app, required),
    }


def _mode_for(app, required: str) -> str:
    mode = app_svc.effective_mode(app)
    if required == "high":
        return "both"  # only card + live face reaches high trust
    if required == "medium" and mode == "card":
        return "both"
    return mode


def describe(params) -> dict:
    req = validate_request(params)
    app = req["app"]
    return {
        "application": app.name, "organization": app.organization.name, "organization_kind": app.organization.kind,
        "mode": req["mode"], "required_trust": req["required_trust"],
        "redirect_host": req["redirect_uri"].split("/")[2],
    }


def issue_challenge(params) -> dict:
    req = validate_request(params)
    if req["mode"] == "card":
        return {"challenge_id": "", "direction": "none", "expires_in": 0}
    return liveness_service.issue_challenge(req["app"].organization)


def authorize(params, qr_token=None, card_image_b64=None, frames_b64=None, challenge_id=None) -> dict:
    req = validate_request(params)
    app, org = req["app"], req["app"].organization
    d = verification_service.evaluate(org, req["mode"], qr_token, card_image_b64, frames_b64, challenge_id)
    if d.granted and not app_repo.is_member_allowed(app, d.member):
        d = verification_service.Decision(False, d.method, "none", d.score, "not_allowed_for_app", d.member)
    if d.granted and not app_svc.trust_satisfies(d.trust, req["required_trust"]):
        d = verification_service.Decision(False, d.method, "none", d.score, "trust_too_low", d.member)
    verification_service.record(org, d, application=app)
    if not d.granted:
        return {"granted": False, "reason": d.reason}

    code = secrets.token_urlsafe(32)
    now = timezone.now()
    code_repository.create(
        code_hash=_hash(code), application=app, member=d.member, redirect_uri=req["redirect_uri"],
        scope=req["scope"], nonce=req["nonce"], code_challenge=req["code_challenge"], trust=d.trust,
        amr=AMR[d.method], auth_time=now, expires_at=now + timedelta(seconds=settings.FACELOCK_OIDC["CODE_TTL"]),
    )
    query = {"code": code, "iss": settings.FACELOCK_OIDC["ISSUER"]}
    if req["state"]:
        query["state"] = req["state"]
    sep = "&" if "?" in req["redirect_uri"] else "?"
    return {
        "granted": True, "member": d.member.full_name, "trust": d.trust,
        "redirect_to": f"{req['redirect_uri']}{sep}{urlencode(query)}",
    }


# ---------------------------------------------------------------- token
def authenticate_client(form, basic_auth: tuple[str, str] | None):
    client_id, client_secret = basic_auth or (form.get("client_id", ""), form.get("client_secret"))
    app = app_repo.get_active_by_client_id(client_id)
    if not app:
        raise OidcError("invalid_client", "Unknown client", 401)
    if app.is_confidential and not secret_matches(app.client_secret_hash, client_secret):
        raise OidcError("invalid_client", "Client authentication failed", 401)
    return app


def exchange(form, basic_auth: tuple[str, str] | None) -> dict:
    if form.get("grant_type") != "authorization_code":
        raise OidcError("unsupported_grant_type", "Only authorization_code is supported")
    app = authenticate_client(form, basic_auth)

    row = code_repository.consume(_hash(form.get("code", "")))
    if not row or row.application_id != app.id:
        raise OidcError("invalid_grant", "Code is invalid, expired or already used")
    if form.get("redirect_uri", row.redirect_uri) != row.redirect_uri:
        raise OidcError("invalid_grant", "redirect_uri does not match the authorize request")
    if not pkce.verify(row.code_challenge, form.get("code_verifier")):
        raise OidcError("invalid_grant", "PKCE verification failed")
    if not row.member.is_active:
        raise OidcError("invalid_grant", "Member is no longer active")

    access, ttl = token_service.access_token(row)
    return {
        "access_token": access, "token_type": "Bearer", "expires_in": ttl,
        "id_token": token_service.id_token(row), "scope": row.scope,
    }


# ---------------------------------------------------------------- userinfo
def userinfo(bearer: str) -> dict:
    claims = token_service.decode_access_token(bearer)
    if not claims:
        raise OidcError("invalid_token", "Access token invalid or expired", 401)
    app = app_repo.get_active_by_client_id(claims["aud"])
    member = Member.objects.filter(public_id=claims["sub"], organization=app.organization if app else None,
                                   is_active=True).select_related("organization").first()
    if not app or not member:
        raise OidcError("invalid_token", "Unknown subject", 401)
    info = {"sub": claims["sub"], "name": member.full_name, "member_no": member.member_no,
            "org": member.organization.slug, "org_name": member.organization.name, "acr": claims.get("acr")}
    if "email" in claims.get("scope", "").split() and member.email:
        info["email"] = member.email
    return info


def introspect(form, basic_auth) -> dict:
    """RFC 7662: lets an app's server ask 'is this token still good?' (revocation-aware, unlike a bare JWT check)."""
    app = authenticate_client(form, basic_auth)
    try:
        info = userinfo(form.get("token", ""))
    except OidcError:
        return {"active": False}
    claims = token_service.decode_access_token(form.get("token", "")) or {}
    if claims.get("aud") != app.client_id:  # never reveal tokens issued to other apps
        return {"active": False}
    return {"active": True, "client_id": app.client_id, "exp": claims.get("exp"), "scope": claims.get("scope"), **info}


def gate_check(bearer: str, min_trust: str = "") -> dict:
    """Forward-auth decision for reverse proxies (nginx auth_request, Traefik forwardAuth, Caddy forward_auth).

    The proxy forwards the visitor's bearer token here; 200 = let the request through, 401/403 = block. This protects
    apps whose code cannot be changed. The app's own minimum trust applies unless a stricter one is requested."""
    info = userinfo(bearer)  # raises 401 invalid_token
    claims = token_service.decode_access_token(bearer) or {}
    app = app_repo.get_active_by_client_id(claims.get("aud", ""))
    required = app.min_trust if app else "high"
    if min_trust in app_svc.TRUST_ORDER and app_svc.TRUST_ORDER[min_trust] > app_svc.TRUST_ORDER[required]:
        required = min_trust
    if not app_svc.trust_satisfies(info.get("acr") or "none", required):
        raise OidcError("insufficient_trust", f"This resource needs trust level '{required}'", 403)
    return info


def discovery() -> dict:
    iss = settings.FACELOCK_OIDC["ISSUER"]
    return {
        "issuer": iss,
        "authorization_endpoint": f"{iss}/oidc/authorize",
        "token_endpoint": f"{iss}/oidc/token",
        "userinfo_endpoint": f"{iss}/oidc/userinfo",
        "introspection_endpoint": f"{iss}/oidc/introspect",
        "jwks_uri": f"{iss}/oidc/jwks.json",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "subject_types_supported": ["public"],
        "id_token_signing_alg_values_supported": ["RS256"],
        "scopes_supported": sorted(SUPPORTED_SCOPES),
        "token_endpoint_auth_methods_supported": ["client_secret_basic", "client_secret_post", "none"],
        "code_challenge_methods_supported": ["S256"],
        "acr_values_supported": ["low", "medium", "high"],
        "claims_supported": ["sub", "name", "member_no", "org", "org_name", "email", "acr", "amr", "auth_time", "nonce"],
    }


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()
