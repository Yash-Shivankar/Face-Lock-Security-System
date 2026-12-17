import base64
import io
from datetime import timedelta

import cv2
from django.conf import settings
from django.utils import timezone
from PIL import Image

from apps.audit.services import audit_service
from apps.passes.repositories import card_repository as repo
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
    return render_card(org.name, member.full_name, member.member_no, token, expires.strftime("%d %b %Y"), portrait)


def revoke_cards(org, actor, member) -> int:
    n = repo.revoke_all_active(member, timezone.now())
    audit_service.record(org, actor, "card.revoked", {"member_id": member.id, "count": n})
    return n


def decode_qr_from_image(img) -> str | None:
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return text or None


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
