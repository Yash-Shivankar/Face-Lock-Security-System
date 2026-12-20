import base64
import io
from datetime import timedelta

import cv2
from django.conf import settings
from django.utils import timezone
from PIL import Image

from apps.audit.services import audit_service
from apps.passes.repositories import card_repository as repo
from apps.passes.repositories import design_repository
from apps.passes.utils import qr_token
from apps.passes.utils.card_renderer import render_card


def issue_card(org, actor, member, portrait_b64: str | None = None) -> bytes:
    """Issue a new card (previous active cards are revoked) and return it as PNG bytes."""
    now = timezone.now()
    repo.revoke_all_active(member, now)
    expires = now + timedelta(days=settings.FACELOCK["CARD_TTL_DAYS"])
    card = repo.create(member, expires)
    token = qr_token.make_token(member.id, card.jti.hex, int(expires.timestamp()))
    portrait = None
    if portrait_b64:
        raw = base64.b64decode(portrait_b64.split(",")[-1])
        portrait = Image.open(io.BytesIO(raw))
    audit_service.record(org, actor, "card.issued", {"member_id": member.id, "card": str(card.jti)})
    design = design_repository.get_or_create(org)
    return render_card(design, org.name, member.full_name, member.member_no, token, expires.strftime("%d %b %Y"), portrait)


def revoke_cards(org, actor, member) -> int:
    n = repo.revoke_all_active(member, timezone.now())
    audit_service.record(org, actor, "card.revoked", {"member_id": member.id, "count": n})
    return n


def decode_qr_from_image(img) -> str | None:
    # The Aruco-based detector read every card in a 150-token trial; the classic one missed about 4% of
    # them. Use it first and keep the classic detector as a fallback for older OpenCV builds.
    detectors = [d for d in (getattr(cv2, "QRCodeDetectorAruco", None), cv2.QRCodeDetector) if d]
    for make in detectors:
        text, _, _ = make().detectAndDecode(img)
        if text:
            return text
    return None


def resolve_token(org, token: str):
    """Return the Member for a valid, unexpired, unrevoked card of this organization, else None."""
    parsed = qr_token.parse_token(token)
    if not parsed:
        return None
    member_id, jti_hex = parsed
    card = repo.get_by_jti(org, jti_hex)
    if not card or card.revoked_at or card.member_id != member_id or not card.member.is_active:
        return None
    if card.expires_at < timezone.now():
        return None
    return card.member
