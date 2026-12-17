from apps.passes.models import IdCard


def create(member, expires_at) -> IdCard:
    return IdCard.objects.create(member=member, expires_at=expires_at)


def get_by_jti(org, jti_hex: str) -> IdCard | None:
    """Scoped to the organization so one tenant can never validate another tenant's card."""
    try:
        return IdCard.objects.select_related("member").filter(member__organization=org, jti=jti_hex).first()
    except Exception:  # malformed uuid
        return None


def list_for_member(member):
    return IdCard.objects.filter(member=member)


def revoke_all_active(member, when) -> int:
    return IdCard.objects.filter(member=member, revoked_at__isnull=True).update(revoked_at=when)
