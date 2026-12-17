from django.utils import timezone

from apps.audit.services import audit_service
from apps.enrollment.services import enrollment_service
from apps.members.repositories import member_repository as repo
from core.exceptions import FaceLockError, NotFoundError


def get_or_404(org, member_id):
    m = repo.get(org, member_id)
    if not m:
        raise NotFoundError("Member not found")
    return m


def create_member(org, actor, data: dict):
    if org.is_personal and repo.count(org) >= 1:
        raise FaceLockError("A personal account holds only one person", "personal_limit")
    if repo.get_by_no(org, data["member_no"]):
        raise FaceLockError("Member number already exists", "duplicate_member")
    consent = data.pop("consent", False)
    member = repo.create(org, consent_at=timezone.now() if consent else None, **data)
    audit_service.record(org, actor, "member.created", {"member_id": member.id, "member_no": member.member_no})
    return member


def update_member(org, actor, member, data: dict):
    consent = data.pop("consent", None)
    if consent and not member.consent_at:
        data["consent_at"] = timezone.now()
    member = repo.save(member, **data)
    audit_service.record(org, actor, "member.updated", {"member_id": member.id})
    return member


def delete_member(org, actor, member):
    """Deleting a member also deletes their biometric templates and cards (privacy: right to erasure)."""
    member_id, member_no = member.id, member.member_no
    repo.delete(member)
    enrollment_service.invalidate_cache(org)
    audit_service.record(org, actor, "member.deleted", {"member_id": member_id, "member_no": member_no})
