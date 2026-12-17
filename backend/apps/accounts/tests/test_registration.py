import pytest

pytestmark = pytest.mark.django_db


def test_personal_account_is_single_member_org(personal):
    c, user = personal
    assert user["account_type"] == "personal" and user["member_id"]
    r = c.post("/api/members/", {"member_no": "2", "full_name": "Second", "consent": True}, format="json")
    assert r.status_code == 400 and r.data["error"] == "personal_limit"


def test_organization_account(org_a):
    c, user = org_a
    assert user["account_type"] == "organization" and user["role"] == "admin"
    r = c.post("/api/members/", {"member_no": "1", "full_name": "Asha Rao", "consent": True}, format="json")
    assert r.status_code == 201


def test_consent_required(client):
    r = client.post("/api/auth/register/personal/", {
        "username": "x", "password": "Str0ng-Passw0rd!", "email": "a@b.co", "full_name": "X", "consent": False,
    }, format="json")
    assert r.status_code == 400


def test_weak_password_rejected(client):
    r = client.post("/api/auth/register/organization/", {
        "username": "x", "password": "123", "email": "a@b.co", "organization_name": "O", "consent": True,
    }, format="json")
    assert r.status_code == 400


def test_login_and_me(client, org_a):
    r = client.post("/api/auth/login/", {"username": "admin_a", "password": "Str0ng-Passw0rd!"}, format="json")
    assert r.status_code == 200 and "access" in r.data


def test_anonymous_cannot_use_api(client):
    assert client.get("/api/members/").status_code == 401
