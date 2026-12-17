from apps.audit.repositories import audit_repository


def record(org, actor, action: str, detail: dict | None = None):
    return audit_repository.create(org, actor, action, detail or {})
