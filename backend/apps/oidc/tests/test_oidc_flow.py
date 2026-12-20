"""'Sign in with FaceLock' end to end. The face/card check itself is covered elsewhere, so here it is
replaced by a stub that returns a chosen result for the application's organization."""
import base64
import json
from urllib.parse import parse_qs, urlparse

import jwt
import pytest

from apps.members.models import Member
from apps.oidc.utils import pkce
from apps.verification.services import verification_service as vs

pytestmark = pytest.mark.django_db
REDIRECT = "http://localhost:4000/callback"


@pytest.fixture
def stub_check(monkeypatch):
    """Make the face/card check succeed for `state['member']` with `state['trust']`."""
    state = {"member": None, "trust": "high", "seen_org": None, "seen_mode": None}

    def fake(org, mode, *a, **k):
        state["seen_org"], state["seen_mode"] = org, mode
        m = state["member"]
        if m is None or m.organization_id != org.id:  # a member of another tenant can never be returned
            return vs.Decision(False, mode, "none", None, "face_unknown", None)
        method = {"high": "both", "medium": "face", "low": "card"}[state["trust"]]
        return vs.Decision(True, method, state["trust"], 0.9, "ok", m)

    monkeypatch.setattr(vs, "_decide", fake)
    return state


def make_app(client, **overrides):
    body = {"name": "Sample App", "redirect_uris": [REDIRECT], "is_confidential": True}
    body.update(overrides)
    r = client.post("/api/applications/", body, format="json")
    assert r.status_code == 201, r.content
    return r.data


def make_member(client, no="1"):
    mid = client.post("/api/members/", {"member_no": no, "full_name": f"Person {no}", "consent": True}, format="json").data["id"]
    return Member.objects.get(pk=mid)


def authorize(client, app, **params):
    p = {"client_id": app["client_id"], "redirect_uri": REDIRECT, "scope": "openid profile", "state": "xyz", "nonce": "n-1"}
    p.update(params)
    return client.post("/api/oidc/authorize/", {"params": p, "frames": [], "challenge_id": "x"}, format="json")


def code_from(resp):
    q = parse_qs(urlparse(resp.data["redirect_to"]).query)
    assert q["state"] == ["xyz"]
    return q["code"][0]


def basic(app):
    return "Basic " + base64.b64encode(f"{app['client_id']}:{app['client_secret']}".encode()).decode()


def test_full_flow_confidential_client(client, org_a, stub_check):
    admin, _ = org_a
    app = make_app(admin)
    assert app["client_secret"] and "client_secret" not in admin.get(f"/api/applications/{app['id']}/").data
    stub_check["member"] = make_member(admin)

    r = authorize(client, app)
    assert r.status_code == 200 and r.data["granted"], r.data
    code = code_from(r)
    tok = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT},
                      HTTP_AUTHORIZATION=basic(app))
    assert tok.status_code == 200, tok.content

    jwk = client.get("/oidc/jwks.json").json()["keys"][0]
    key = jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk))
    claims = jwt.decode(tok.data["id_token"], key, algorithms=["RS256"], audience=app["client_id"])
    assert claims["nonce"] == "n-1" and claims["acr"] == "high" and "face" in claims["amr"]
    assert claims["sub"] == str(stub_check["member"].public_id) and claims["name"] == "Person 1"

    info = client.get("/oidc/userinfo", HTTP_AUTHORIZATION=f"Bearer {tok.data['access_token']}")
    assert info.status_code == 200 and info.data["sub"] == claims["sub"]

    again = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT},
                        HTTP_AUTHORIZATION=basic(app))
    assert again.status_code == 400 and again.data["error"] == "invalid_grant"  # one-time code


def test_wrong_secret_rejected(client, org_a, stub_check):
    admin, _ = org_a
    app = make_app(admin)
    stub_check["member"] = make_member(admin)
    code = code_from(authorize(client, app))
    app["client_secret"] = "wrong"
    r = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code}, HTTP_AUTHORIZATION=basic(app))
    assert r.status_code == 401


def test_public_client_needs_pkce(client, org_a, stub_check):
    admin, _ = org_a
    app = make_app(admin, is_confidential=False)
    assert app["client_secret"] is None
    stub_check["member"] = make_member(admin)
    assert authorize(client, app).data["error"] == "invalid_request"  # no code_challenge

    verifier = "v" * 50
    code = code_from(authorize(client, app, code_challenge=pkce.s256(verifier), code_challenge_method="S256"))
    bad = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code, "client_id": app["client_id"],
                                      "code_verifier": "x" * 50})
    assert bad.status_code == 400
    code = code_from(authorize(client, app, code_challenge=pkce.s256(verifier)))
    ok = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code, "client_id": app["client_id"],
                                     "code_verifier": verifier, "redirect_uri": REDIRECT})
    assert ok.status_code == 200 and "id_token" in ok.data


def test_unregistered_redirect_never_used(client, org_a, stub_check):
    admin, _ = org_a
    app = make_app(admin)
    stub_check["member"] = make_member(admin)
    r = authorize(client, app, redirect_uri="https://evil.example/steal")
    assert r.status_code == 400 and "redirect_to" not in r.data


def test_redirect_uri_must_be_https_unless_localhost(org_a):
    admin, _ = org_a
    r = admin.post("/api/applications/", {"name": "x", "redirect_uris": ["http://example.com/cb"]}, format="json")
    assert r.status_code == 400


def test_access_list_blocks_other_members(client, org_a, stub_check):
    admin, _ = org_a
    allowed, other = make_member(admin, "1"), make_member(admin, "2")
    app = make_app(admin, allow_all_members=False, allowed_member_ids=[allowed.id])
    stub_check["member"] = other
    r = authorize(client, app)
    assert r.data == {"granted": False, "reason": "not_allowed_for_app"}
    stub_check["member"] = allowed
    assert authorize(client, app).data["granted"]


def test_step_up_high_forces_card_and_face(client, org_a, stub_check):
    admin, _ = org_a
    admin.patch("/api/organization/", {"unlock_mode": "face"}, format="json")
    app = make_app(admin)
    stub_check["member"], stub_check["trust"] = make_member(admin), "medium"
    assert authorize(client, app).data["granted"]  # normal sign-in: face is enough
    r = authorize(client, app, acr_values="high")  # sensitive action asks for step-up
    assert stub_check["seen_mode"] == "both" and r.data["reason"] == "trust_too_low"


def test_member_of_another_org_cannot_sign_in(client, org_a, org_b, stub_check):
    a, _ = org_a
    b, _ = org_b
    app_a = make_app(a)
    stub_check["member"] = make_member(b)  # enrolled only in org B
    r = authorize(client, app_a)
    assert not r.data["granted"] and stub_check["seen_org"].name == "Acme Clinic"


def test_other_org_cannot_see_or_edit_app(org_a, org_b):
    a, _ = org_a
    b, _ = org_b
    app = make_app(a)
    assert b.get(f"/api/applications/{app['id']}/").status_code == 404
    assert b.delete(f"/api/applications/{app['id']}/").status_code == 404
    assert b.get("/api/applications/").data == []


def test_discovery_and_authorize_redirect(client, org_a):
    admin, _ = org_a
    app = make_app(admin)
    d = client.get("/.well-known/openid-configuration").json()
    assert d["token_endpoint"].endswith("/oidc/token") and "S256" in d["code_challenge_methods_supported"]
    r = client.get(f"/oidc/authorize?client_id={app['client_id']}&redirect_uri={REDIRECT}")
    assert r.status_code == 302 and "/authorize?client_id=" in r["Location"]
    info = client.get(f"/api/oidc/authorize/info/?client_id={app['client_id']}&redirect_uri={REDIRECT}")
    assert info.data["application"] == "Sample App" and info.data["redirect_host"] == "localhost:4000"


def _token_for(client, admin, stub_check, **app_overrides):
    app = make_app(admin, **app_overrides)
    stub_check["member"] = stub_check["member"] or make_member(admin)
    code = code_from(authorize(client, app))
    tok = client.post("/oidc/token", {"grant_type": "authorization_code", "code": code, "redirect_uri": REDIRECT},
                      HTTP_AUTHORIZATION=basic(app))
    return app, tok.data["access_token"]


def test_gate_check_allows_valid_token_and_blocks_missing_or_weak(client, org_a, stub_check):
    admin, _ = org_a
    stub_check["trust"] = "medium"
    app, token = _token_for(client, admin, stub_check)
    assert client.get("/gate/check").status_code == 401
    assert client.get("/gate/check", HTTP_AUTHORIZATION="Bearer junk").status_code == 401
    ok = client.get("/gate/check", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert ok.status_code == 200 and ok["X-FaceLock-Trust"] == "medium" and ok["X-FaceLock-Org"]
    assert client.get("/gate/check?min_trust=high", HTTP_AUTHORIZATION=f"Bearer {token}").status_code == 403


def test_introspection_is_per_client_and_requires_secret(client, org_a, stub_check):
    admin, _ = org_a
    app, token = _token_for(client, admin, stub_check)
    other = make_app(admin, name="Other App")
    r = client.post("/oidc/introspect", {"token": token}, HTTP_AUTHORIZATION=basic(app))
    assert r.data["active"] is True and r.data["client_id"] == app["client_id"]
    assert client.post("/oidc/introspect", {"token": token}, HTTP_AUTHORIZATION=basic(other)).data == {"active": False}
    assert client.post("/oidc/introspect", {"token": "x"}, HTTP_AUTHORIZATION=basic(app)).data == {"active": False}
    bad = "Basic " + base64.b64encode(f"{app['client_id']}:wrong".encode()).decode()
    assert client.post("/oidc/introspect", {"token": token}, HTTP_AUTHORIZATION=bad).status_code == 401
