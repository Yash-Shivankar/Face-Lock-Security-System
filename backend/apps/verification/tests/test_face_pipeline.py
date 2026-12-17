"""End-to-end face test on real photos. Skipped unless FACELOCK_SAMPLE_DIR points at a folder with
Rajorg.png / RAmorg.png style images (kept outside the repo: they are photos of real people)."""
import base64
import os
from pathlib import Path

import pytest

from apps.verification.services import liveness_service

SAMPLES = os.getenv("FACELOCK_SAMPLE_DIR")
pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(not SAMPLES or not (Path(SAMPLES) / "Rajorg.png").exists(), reason="no sample photos"),
]


def b64(name):
    return "data:image/png;base64," + base64.b64encode((Path(SAMPLES) / name).read_bytes()).decode()


@pytest.fixture
def no_liveness(monkeypatch):
    """Photos cannot turn their heads, so bypass the head-turn check to test detection/matching/cards."""
    monkeypatch.setattr(liveness_service, "evaluate", lambda yaws, direction: (True, "ok"))


def _enroll_with_card(client, no, name, photo):
    mid = client.post("/api/members/", {"member_no": no, "full_name": name, "consent": True}, format="json").data["id"]
    r = client.post(f"/api/enrollment/{mid}/", {"images": [b64(photo)]}, format="json")
    assert r.status_code == 200, r.content
    card = client.post(f"/api/cards/{mid}/issue/")
    assert card.status_code == 200
    return mid, "data:image/png;base64," + base64.b64encode(card.content).decode()


def _frames(photo, n=5):
    return [b64(photo)] * n


def _verify(client, card_img, photo):
    ch = client.post("/api/verify/challenge/").data
    body = {"challenge_id": ch["challenge_id"], "frames": _frames(photo), "card_image": card_img}
    return client.post("/api/verify/", body, format="json").data


def test_card_plus_face_grants_owner_and_denies_other_person(org_a, no_liveness):
    c, _ = org_a
    _, raj_card = _enroll_with_card(c, "1", "Raj", "Rajorg.png")
    _enroll_with_card(c, "2", "Ram", "RAmorg.png")
    ok = _verify(c, raj_card, "Rajorg.png")
    assert ok["granted"] and ok["trust"] == "high" and ok["member"]["member_no"] == "1"
    bad = _verify(c, raj_card, "RAmorg.png")  # someone else holding Raj's card
    assert not bad["granted"] and bad["reason"] == "face_mismatch"


def test_challenge_cannot_be_replayed(org_a, no_liveness):
    c, _ = org_a
    _, card = _enroll_with_card(c, "1", "Raj", "Rajorg.png")
    ch = c.post("/api/verify/challenge/").data
    body = {"challenge_id": ch["challenge_id"], "frames": _frames("Rajorg.png"), "card_image": card}
    first = c.post("/api/verify/", body, format="json").data
    assert first["granted"], first
    assert c.post("/api/verify/", body, format="json").status_code == 400


def test_static_photo_fails_real_liveness(org_a):
    c, _ = org_a
    _, card = _enroll_with_card(c, "1", "Raj", "Rajorg.png")
    r = _verify(c, card, "Rajorg.png")  # real liveness: five identical frames never turn
    assert not r["granted"] and r["reason"] == "liveness_failed"


def test_face_only_mode_identifies_within_org(org_a, no_liveness):
    c, _ = org_a
    c.patch("/api/organization/", {"unlock_mode": "face"}, format="json")
    _enroll_with_card(c, "1", "Raj", "Rajorg.png")
    _enroll_with_card(c, "2", "Ram", "RAmorg.png")
    r = _verify(c, None, "Rajorg.png")
    assert r["granted"] and r["trust"] == "medium" and r["member"]["full_name"] == "Raj"


def test_tenant_cannot_identify_face_enrolled_elsewhere(org_a, org_b, no_liveness):
    a, _ = org_a
    b, _ = org_b
    b.patch("/api/organization/", {"unlock_mode": "face"}, format="json")
    _enroll_with_card(a, "1", "Raj", "Rajorg.png")
    _enroll_with_card(b, "9", "Ram", "RAmorg.png")
    r = _verify(b, None, "Rajorg.png")  # Raj exists only in org A
    assert not r["granted"]

