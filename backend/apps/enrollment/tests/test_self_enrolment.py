import pytest

from apps.enrollment.repositories import template_repository as templates
from apps.enrollment.services import enrollment_service
from apps.members.models import Member

pytestmark = pytest.mark.django_db


def _member(client):
    mid = client.post("/api/members/", {"member_no": "7", "full_name": "Asha"}, format="json").data["id"]
    return mid


def test_link_flow_requires_consent_and_is_single_use(org_a, client, monkeypatch):
    admin, _ = org_a
    mid = _member(admin)
    link = admin.post(f"/api/enrollment/{mid}/link/").data
    token = link["token"]

    info = client.get(f"/api/enrollment/self/{token}/")  # public, no login
    assert info.status_code == 200 and info.data["full_name"] == "Asha"

    assert client.post(f"/api/enrollment/self/{token}/", {"images": ["x"]}, format="json").data["error"] == "no_consent"

    # The face model is covered by its own tests; here enrol() is replaced to check the link logic.
    def fake_enroll(org, actor, member, images, replace=True):
        templates.add(member, b"vec")
        return 1
    monkeypatch.setattr(enrollment_service, "enroll", fake_enroll)
    ok = client.post(f"/api/enrollment/self/{token}/", {"consent": True, "images": ["x"]}, format="json")
    assert ok.status_code == 200 and ok.data["templates"] == 1
    assert Member.objects.get(pk=mid).consent_at is not None

    again = client.get(f"/api/enrollment/self/{token}/")  # used link is refused
    assert again.status_code == 400 and again.data["error"] == "bad_link"
    assert admin.post(f"/api/enrollment/{mid}/link/").data["error"] == "already_enrolled"


def test_link_rejects_garbage_cross_tenant_and_non_admin(org_a, org_b, client):
    a, _ = org_a
    b, _ = org_b
    mid = _member(a)
    assert client.get("/api/enrollment/self/not-a-token/").data["error"] == "bad_link"
    assert b.post(f"/api/enrollment/{mid}/link/").status_code == 404
    assert client.post(f"/api/enrollment/{mid}/link/").status_code in (401, 403)
