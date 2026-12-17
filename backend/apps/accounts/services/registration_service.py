"""Two ways to join FaceLock.

* Personal: one person, self-service. Internally a personal "organization" with a single member
  (the account holder), so all tenant isolation and unlock logic is reused unchanged.
* Organization: a company/college/clinic registers, becomes a tenant and gets an admin. The admin
  then enrols members, who each receive an organization-branded ID card.
"""
import secrets

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import User
from apps.audit.services import audit_service
from apps.members.repositories import member_repository
from apps.organizations.models import Organization
from apps.organizations.repositories import organization_repository as org_repo


def _unique_slug(base: str) -> str:
    slug = slugify(base)[:40] or "org"
    while org_repo.slug_exists(slug):
        slug = f"{slugify(base)[:32] or 'org'}-{secrets.token_hex(3)}"
    return slug


@transaction.atomic
def register_personal(data: dict) -> User:
    org = org_repo.create(
        kind=Organization.Kind.PERSONAL, name=data["full_name"], slug=_unique_slug(data["full_name"]),
        unlock_mode=Organization.UnlockMode.BOTH,
    )
    user = User.objects.create_user(
        username=data["username"], email=data["email"], password=data["password"],
        organization=org, role=User.Role.ADMIN, first_name=data["full_name"][:150],
    )
    member_repository.create(
        org, user=user, member_no="SELF", full_name=data["full_name"], email=data["email"], consent_at=timezone.now()
    )
    audit_service.record(org, user, "account.registered", {"kind": "personal"})
    return user


@transaction.atomic
def register_organization(data: dict) -> User:
    org = org_repo.create(
        kind=Organization.Kind.ORGANIZATION, name=data["organization_name"],
        slug=_unique_slug(data["organization_name"]),
    )
    user = User.objects.create_user(
        username=data["username"], email=data["email"], password=data["password"],
        organization=org, role=User.Role.ADMIN, first_name=data.get("admin_full_name", "")[:150],
    )
    audit_service.record(org, user, "account.registered", {"kind": "organization"})
    return user
