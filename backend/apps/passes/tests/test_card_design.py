import base64
import io

import cv2
import numpy as np
import pytest
from PIL import Image

from apps.passes.models import CardDesign, IdCard
from apps.passes.services import card_service
from apps.passes.utils import qr_token
from apps.passes.utils.card_renderer import QR_PANEL, render_card

pytestmark = pytest.mark.django_db


def _decode(png: bytes):
    """Read the QR from the whole card, exactly as the scanner would."""
    return card_service.decode_qr_from_image(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR))


def _logo_b64(fmt="PNG", size=(900, 900)):
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 30, 30)).save(buf, format=fmt)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _member(client):
    return client.post("/api/members/", {"member_no": "1", "full_name": "Asha", "consent": True}, format="json").data["id"]


def test_default_design_is_created_and_updatable(org_a):
    a, _ = org_a
    assert a.get("/api/cards/design/").data["template"] == "classic"
    r = a.patch("/api/cards/design/", {"template": "bold", "primary_color": "#7c3aed", "show_member_no": False}, format="json")
    assert r.status_code == 200 and r.data["template"] == "bold" and r.data["show_member_no"] is False
    assert a.get("/api/cards/design/").data["primary_color"] == "#7c3aed"


def test_bad_values_rejected(org_a):
    a, _ = org_a
    assert a.patch("/api/cards/design/", {"primary_color": "red"}, format="json").status_code == 400
    assert a.patch("/api/cards/design/", {"primary_color": "#12345"}, format="json").status_code == 400
    assert a.patch("/api/cards/design/", {"template": "neon"}, format="json").status_code == 400
    assert a.patch("/api/cards/design/", {"card_title": "x" * 31}, format="json").status_code == 400


@pytest.mark.parametrize("template", ["classic", "modern", "minimal", "bold"])
@pytest.mark.parametrize("colors", [
    {"primary_color": "#ffffff", "background_color": "#ffffff", "text_color": "#ffffff"},  # everything white
    {"primary_color": "#000000", "background_color": "#000000", "text_color": "#000000", "accent_color": "#000000"},
    {"primary_color": "#ff00ff", "background_color": "#00ff00", "text_color": "#ffff00"},  # garish
])
def test_issued_card_qr_always_scans_and_validates(org_a, template, colors):
    """The key promise: no design can break the signed QR."""
    a, _ = org_a
    a.patch("/api/cards/design/", {"template": template, "show_photo": True, **colors}, format="json")
    a.put("/api/cards/design/logo/", {"logo": _logo_b64()}, format="json")
    mid = _member(a)
    r = a.post(f"/api/cards/{mid}/issue/")
    assert r.status_code == 200
    token = _decode(r.content)
    assert token and qr_token.parse_token(token) == (mid, IdCard.objects.get().jti.hex)


def test_long_texts_do_not_break_the_card(org_a):
    a, _ = org_a
    a.patch("/api/cards/design/", {"header_text": "W" * 60, "footer_text": "F" * 120, "card_title": "T" * 30}, format="json")
    mid = a.post("/api/members/", {"member_no": "9" * 40, "full_name": "N" * 150, "consent": True}, format="json").data["id"]
    assert _decode(a.post(f"/api/cards/{mid}/issue/").content)


def test_hiding_fields_still_renders(org_a):
    a, _ = org_a
    hide = {"show_photo": False, "show_member_no": False, "show_expiry": False, "show_org_name": False}
    a.patch("/api/cards/design/", hide, format="json")
    mid = _member(a)
    assert _decode(a.post(f"/api/cards/{mid}/issue/").content)


def test_logo_validated_and_normalised(org_a):
    a, _ = org_a
    r = a.put("/api/cards/design/logo/", {"logo": _logo_b64()}, format="json")
    assert r.status_code == 200 and r.data["has_logo"] is True
    stored = bytes(CardDesign.objects.get().logo_png)
    assert Image.open(io.BytesIO(stored)).size[0] <= 400  # shrunk
    assert a.put("/api/cards/design/logo/", {"logo": "not base64!!"}, format="json").status_code == 400
    junk = "data:image/png;base64," + base64.b64encode(b"<svg onload=alert(1)>").decode()
    assert a.put("/api/cards/design/logo/", {"logo": junk}, format="json").status_code == 400
    big = "data:image/png;base64," + base64.b64encode(b"\0" * (3 * 1024 * 1024)).decode()
    assert a.put("/api/cards/design/logo/", {"logo": big}, format="json").status_code == 400
    assert a.delete("/api/cards/design/logo/").data["has_logo"] is False


def test_preview_uses_draft_without_saving_and_cannot_unlock(org_a):
    a, _ = org_a
    r = a.post("/api/cards/design/preview/", {"design": {"template": "modern", "primary_color": "#123456"}}, format="json")
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"
    assert a.get("/api/cards/design/").data["template"] == "classic"  # draft not persisted
    assert not CardDesign.objects.filter(template="modern").exists()
    token = _decode(r.content)
    from apps.organizations.models import Organization
    org = Organization.objects.get(name="Acme Clinic")
    assert card_service.resolve_token(org, token) is None  # matches no card
    back = {"side": "back", "design": {"back_text": "Call 555"}}
    assert a.post("/api/cards/design/preview/", back, format="json").status_code == 200
    bad = {"design": {"primary_color": "nope"}}
    assert a.post("/api/cards/design/preview/", bad, format="json").status_code == 400


def test_designs_are_per_tenant(org_a, org_b):
    a, _ = org_a
    b, _ = org_b
    a.patch("/api/cards/design/", {"template": "bold", "header_text": "Acme Pass"}, format="json")
    assert b.get("/api/cards/design/").data["template"] == "classic"
    assert b.get("/api/cards/design/").data["header_text"] == ""


def test_anonymous_refused(client):
    assert client.get("/api/cards/design/").status_code in (401, 403)


def test_personal_account_can_customise(personal):
    c, _ = personal
    r = c.patch("/api/cards/design/", {"template": "minimal"}, format="json")
    assert r.status_code == 200


def test_qr_panel_is_pixel_identical_whatever_the_design():
    """Strongest form of 'the QR stays intact': two very different designs draw the same QR pixels."""
    token = qr_token.make_token(5, "cd" * 16, 4102444800)
    plain = render_card(CardDesign(), "Org", "Asha", "1", token, "01 Jan 2030")
    wild = render_card(CardDesign(template="bold", primary_color="#000000", background_color="#ff00ff", text_color="#00ff00",
                                  accent_color="#ffff00"), "Org", "Asha", "1", token, "01 Jan 2030")
    crop = lambda png: Image.open(io.BytesIO(png)).convert("RGB").crop(QR_PANEL).tobytes()  # noqa: E731
    assert crop(plain) == crop(wild)
    assert _decode(wild) == token
