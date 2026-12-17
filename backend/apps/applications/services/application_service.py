from apps.applications.repositories import application_repository as repo
from apps.applications.utils import secrets as sec
from apps.audit.services import audit_service
from apps.members.models import Member
from core.exceptions import FaceLockError, NotFoundError

TRUST_ORDER = {"none": 0, "low": 1, "medium": 2, "high": 3}


def get_or_404(org, app_id):
    app = repo.get(org, app_id)
    if not app:
        raise NotFoundError("Application not found")
    return app


def _members_of_org(org, ids):
    ids = list(set(ids or []))
    members = list(Member.objects.filter(organization=org, pk__in=ids))
    if len(members) != len(ids):  # an id from another organization or a deleted member
        raise FaceLockError("Some selected members do not belong to this organization", "bad_members")
    return members


def create_app(org, actor, data: dict) -> tuple:
    member_ids = data.pop("allowed_member_ids", None)
    secret = sec.new_client_secret() if data.get("is_confidential", True) else None
    app = repo.create(org, client_id=sec.new_client_id(), client_secret_hash=sec.hash_secret(secret) if secret else "", **data)
    if member_ids is not None:
        repo.set_allowed_members(app, _members_of_org(org, member_ids))
    audit_service.record(org, actor, "application.created", {"application_id": app.id, "name": app.name})
    return app, secret


def update_app(org, actor, app, data: dict):
    member_ids = data.pop("allowed_member_ids", None)
    app = repo.save(app, **data)
    if member_ids is not None:
        repo.set_allowed_members(app, _members_of_org(org, member_ids))
    audit_service.record(org, actor, "application.updated", {"application_id": app.id})
    return app


def rotate_secret(org, actor, app) -> str:
    if not app.is_confidential:
        raise FaceLockError("Public (PKCE-only) applications have no secret", "no_secret")
    secret = sec.new_client_secret()
    repo.save(app, client_secret_hash=sec.hash_secret(secret))
    audit_service.record(org, actor, "application.secret_rotated", {"application_id": app.id})
    return secret


def delete_app(org, actor, app):
    audit_service.record(org, actor, "application.deleted", {"application_id": app.id, "name": app.name})
    repo.delete(app)


def effective_mode(app) -> str:
    """The stricter of what the app asks for and what the organization requires."""
    org_mode = app.organization.unlock_mode
    if app.unlock_mode == "inherit":
        return org_mode
    rank = {"card": 1, "face": 2, "both": 3}
    return app.unlock_mode if rank[app.unlock_mode] >= rank[org_mode] else org_mode


def trust_satisfies(actual: str, required: str) -> bool:
    return TRUST_ORDER.get(actual, 0) >= TRUST_ORDER.get(required, 0)
