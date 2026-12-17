"""All member queries are scoped to an organization: this is the tenant-isolation choke point."""
from django.db.models import Count, Q

from apps.members.models import Member


def list_for_org(org, search: str = ""):
    qs = Member.objects.filter(organization=org).annotate(template_count=Count("templates"))
    if search:
        qs = qs.filter(Q(full_name__icontains=search) | Q(member_no__icontains=search))
    return qs


def get(org, member_id: int) -> Member | None:
    return Member.objects.filter(organization=org, pk=member_id).first()


def get_by_no(org, member_no: str) -> Member | None:
    return Member.objects.filter(organization=org, member_no=member_no).first()


def create(org, **fields) -> Member:
    return Member.objects.create(organization=org, **fields)


def save(member: Member, **fields) -> Member:
    for k, v in fields.items():
        setattr(member, k, v)
    member.save()
    return member


def delete(member: Member) -> None:
    member.delete()


def count(org) -> int:
    return Member.objects.filter(organization=org).count()
