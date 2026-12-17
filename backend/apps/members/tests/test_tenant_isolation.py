import pytest

pytestmark = pytest.mark.django_db


def test_org_cannot_see_or_touch_other_orgs_members(org_a, org_b):
    a, _ = org_a
    b, _ = org_b
    mid = a.post("/api/members/", {"member_no": "1", "full_name": "Asha", "consent": True}, format="json").data["id"]
    assert b.get("/api/members/").data["count"] == 0
    assert b.get(f"/api/members/{mid}/").status_code == 404
    assert b.patch(f"/api/members/{mid}/", {"full_name": "Hacked"}, format="json").status_code == 404
    assert b.delete(f"/api/members/{mid}/").status_code == 404
    assert b.post(f"/api/cards/{mid}/issue/").status_code == 404
    assert b.post(f"/api/enrollment/{mid}/", {"images": []}, format="json").status_code == 404
    assert a.get(f"/api/members/{mid}/").data["full_name"] == "Asha"


def test_duplicate_member_no_same_org_only(org_a, org_b):
    a, _ = org_a
    b, _ = org_b
    body = {"member_no": "1", "full_name": "X", "consent": True}
    assert a.post("/api/members/", body, format="json").status_code == 201
    assert a.post("/api/members/", body, format="json").status_code == 400
    assert b.post("/api/members/", body, format="json").status_code == 201


def test_card_issue_and_cross_tenant_card_rejected(org_a, org_b):
    from apps.organizations.models import Organization
    from apps.passes.services import card_service
    a, _ = org_a
    mid = a.post("/api/members/", {"member_no": "1", "full_name": "Asha", "consent": True}, format="json").data["id"]
    r = a.post(f"/api/cards/{mid}/issue/")
    assert r.status_code == 200 and r["Content-Type"] == "image/png" and r.content[:4] == b"\x89PNG"
    from apps.passes.models import IdCard
    from apps.passes.utils import qr_token
    card = IdCard.objects.get()
    token = qr_token.make_token(mid, card.jti.hex, int(card.expires_at.timestamp()))
    org_a_obj = Organization.objects.get(name="Acme Clinic")
    org_b_obj = Organization.objects.get(name="Beta College")
    assert card_service.resolve_token(org_a_obj, token).id == mid
    assert card_service.resolve_token(org_b_obj, token) is None  # other tenant
    a.post(f"/api/cards/{mid}/revoke/")
    assert card_service.resolve_token(org_a_obj, token) is None  # revoked


def test_reissue_revokes_previous_card(org_a):
    from apps.organizations.models import Organization
    from apps.passes.models import IdCard
    from apps.passes.services import card_service
    from apps.passes.utils import qr_token
    a, _ = org_a
    mid = a.post("/api/members/", {"member_no": "1", "full_name": "Asha", "consent": True}, format="json").data["id"]
    a.post(f"/api/cards/{mid}/issue/")
    old = IdCard.objects.get()
    old_token = qr_token.make_token(mid, old.jti.hex, int(old.expires_at.timestamp()))
    a.post(f"/api/cards/{mid}/issue/")
    org = Organization.objects.get(name="Acme Clinic")
    assert card_service.resolve_token(org, old_token) is None


def test_member_list_is_paginated_and_searchable(org_a):
    a, _ = org_a
    for i in range(30):
        a.post("/api/members/", {"member_no": f"{i:03}", "full_name": f"Person {i}", "consent": True}, format="json")
    r = a.get("/api/members/?page=2&page_size=25").data
    assert r["count"] == 30 and len(r["results"]) == 5 and r["page"] == 2
    assert a.get("/api/members/?q=Person 7").data["count"] == 1
    assert a.get("/api/access-events/").data["summary"]["members"] == 30
