from django.db.models import Count

from apps.attendance.models import AccessEvent


def create(org, **fields) -> AccessEvent:
    return AccessEvent.objects.create(organization=org, **fields)


def list_for_org(org, result: str | None = None, limit: int = 200):
    qs = AccessEvent.objects.filter(organization=org).select_related("member", "application")
    if result:
        qs = qs.filter(result=result)
    return qs[:limit]


def summary(org, since):
    return dict(
        AccessEvent.objects.filter(organization=org, created_at__gte=since)
        .values_list("result").annotate(n=Count("id"))
    )
