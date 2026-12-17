from django.db import transaction
from django.utils import timezone

from apps.oidc.models import AuthorizationCode


def create(**fields) -> AuthorizationCode:
    return AuthorizationCode.objects.create(**fields)


@transaction.atomic
def consume(code_hash: str) -> AuthorizationCode | None:
    """Mark the code used and return it, exactly once. A second exchange of the same code gets None."""
    row = (AuthorizationCode.objects.select_for_update()
           .select_related("application__organization", "member").filter(code_hash=code_hash).first())
    if not row or row.used_at is not None or row.expires_at < timezone.now():
        return None
    row.used_at = timezone.now()
    row.save(update_fields=["used_at"])
    return row


def purge_expired(before) -> int:
    return AuthorizationCode.objects.filter(expires_at__lt=before).delete()[0]
