from apps.audit.services import audit_service
from apps.organizations.repositories import organization_repository as repo


def update_settings(org, actor, **fields):
    org = repo.save(org, **fields)
    audit_service.record(org, actor, "organization.settings_updated", fields)
    return org
