import csv
import io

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


MAX_IMPORT_ROWS = 2000


def import_members(org, actor, csv_text: str, consent: bool) -> dict:
    """Bulk-create members from CSV (columns: member_no, full_name, optional email).

    Why row-level results: one bad row must not block 1,999 good ones, and the admin needs to know exactly which
    lines to fix. Duplicates are skipped, not overwritten, so re-uploading the same file is safe (idempotent).
    """
    if org.is_personal:
        raise FaceLockError("Personal accounts hold only one person", "personal_limit")
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    fields = {(f or "").strip().lower() for f in (reader.fieldnames or [])}
    if not {"member_no", "full_name"} <= fields:
        raise FaceLockError("CSV needs a header row with member_no and full_name (email optional)", "bad_csv")
    created, skipped, errors = 0, 0, []
    for line, raw in enumerate(reader, start=2):
        if line - 1 > MAX_IMPORT_ROWS:
            raise FaceLockError(f"At most {MAX_IMPORT_ROWS} rows per import", "too_many_rows")
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items()}
        no, name, email = row.get("member_no", ""), row.get("full_name", ""), row.get("email", "")
        if not no or not name or len(no) > 40 or len(name) > 200:
            errors.append({"line": line, "error": "member_no and full_name are required (max 40 / 200 chars)"})
            continue
        if email and ("@" not in email or " " in email):
            errors.append({"line": line, "error": "invalid email"})
            continue
        if repo.get_by_no(org, no):
            skipped += 1
            continue
        repo.create(org, member_no=no, full_name=name, email=email, consent_at=timezone.now() if consent else None)
        created += 1
    audit_service.record(org, actor, "member.imported", {"created": created, "skipped": skipped, "errors": len(errors)})
    return {"created": created, "skipped": skipped, "errors": errors}
