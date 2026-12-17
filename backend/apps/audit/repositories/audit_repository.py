from apps.audit.models import AuditLog


def create(org, actor, action: str, detail: dict) -> AuditLog:
    return AuditLog.objects.create(organization=org, actor=actor, action=action, detail=detail)


def list_for_org(org, limit: int = 200):
    return AuditLog.objects.filter(organization=org).select_related("actor")[:limit]
