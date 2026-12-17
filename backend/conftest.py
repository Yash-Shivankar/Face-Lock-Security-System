import pytest
from rest_framework.test import APIClient


@pytest.fixture
def client():
    return APIClient()


def _register(client, kind, **extra):
    payload = {"username": extra.pop("username"), "password": "Str0ng-Passw0rd!", "email": "a@example.com", "consent": True}
    payload.update(extra)
    r = client.post(f"/api/auth/register/{kind}/", payload, format="json")
    assert r.status_code == 201, r.content
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    return c, r.data["user"]


@pytest.fixture
def org_a(client):
    return _register(client, "organization", username="admin_a", organization_name="Acme Clinic")


@pytest.fixture
def org_b(client):
    return _register(client, "organization", username="admin_b", organization_name="Beta College")


@pytest.fixture
def personal(client):
    return _register(client, "personal", username="solo", full_name="Solo Person")


@pytest.fixture(autouse=True)
def _reset_throttles():
    """Rate limits live in the cache; clear it so tests do not throttle each other."""
    from django.core.cache import cache
    cache.clear()
    yield
