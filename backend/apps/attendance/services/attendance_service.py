from datetime import timedelta

from django.utils import timezone

from apps.attendance.repositories import event_repository as repo


def log_attempt(org, member, method: str, granted: bool, trust: str, score: float | None, reason: str = "",
                application=None):
    return repo.create(
        org, member=member, method=method, result="granted" if granted else "denied",
        trust=trust, score=score, reason=reason, application=application,
    )


def recent_events(org, result=None):
    return [
        {
            "id": e.id, "member": e.member.full_name if e.member else None,
            "member_no": e.member.member_no if e.member else None, "method": e.method,
            "application": e.application.name if e.application else None,
            "result": e.result, "trust": e.trust,
            "score": round(e.score, 3) if e.score is not None else None,
            "reason": e.reason, "created_at": e.created_at,
        }
        for e in repo.list_for_org(org, result)
    ]


def last_24h_summary(org):
    s = repo.summary(org, timezone.now() - timedelta(hours=24))
    return {"granted": s.get("granted", 0), "denied": s.get("denied", 0)}
