import base64
import binascii
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit.services import audit_service
from apps.passes.models import CardDesign
from apps.passes.repositories import design_repository as repo
from apps.passes.serializers.design_serializers import CardDesignSerializer
from apps.passes.utils import qr_token
from apps.passes.utils.card_design import normalise_logo
from apps.passes.utils.card_renderer import render_back, render_card


def get_design(org) -> CardDesign:
    return repo.get_or_create(org)


def update_design(org, actor, **fields) -> CardDesign:
    design = repo.save(repo.get_or_create(org), **fields)
    audit_service.record(org, actor, "card.design_updated", {k: v for k, v in fields.items()})
    return design


def set_logo(org, actor, data: str) -> CardDesign:
    try:
        raw = base64.b64decode(data.split(",")[-1], validate=True)
    except binascii.Error:
        raise ValidationError({"logo": "Not valid image data"}) from None
    try:
        png = normalise_logo(raw)
    except ValueError as e:
        raise ValidationError({"logo": str(e)}) from None
    design = repo.save(repo.get_or_create(org), logo_png=png)
    audit_service.record(org, actor, "card.logo_set", {})
    return design


def remove_logo(org, actor) -> CardDesign:
    design = repo.save(repo.get_or_create(org), logo_png=None)
    audit_service.record(org, actor, "card.logo_removed", {})
    return design


def preview(org, overrides: dict, side: str) -> bytes:
    """Render with the unsaved draft laid over the saved design, using the same renderer as real cards.

    Sample member data only, and a QR that matches no issued card, so a preview can never be used to unlock anything.
    """
    design = repo.get_or_create(org)
    ser = CardDesignSerializer(design, data=overrides, partial=True)
    ser.is_valid(raise_exception=True)
    for k, v in ser.validated_data.items():  # applied in memory only, never saved
        setattr(design, k, v)
    if side == "back":
        return render_back(design, org.name)
    token = qr_token.make_token(0, "0" * 32, int((timezone.now() + timedelta(days=30)).timestamp()))
    return render_card(design, org.name, "Alex Sample", "0001", token, "01 Jan 2030")


def render_back_for_org(org) -> bytes:
    return render_back(repo.get_or_create(org), org.name)
