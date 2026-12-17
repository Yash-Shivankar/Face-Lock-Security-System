from apps.enrollment.models import FaceTemplate


def add(member, encrypted: bytes) -> FaceTemplate:
    return FaceTemplate.objects.create(member=member, embedding_enc=encrypted)


def delete_for_member(member) -> int:
    return FaceTemplate.objects.filter(member=member).delete()[0]


def count_for_member(member) -> int:
    return FaceTemplate.objects.filter(member=member).count()


def all_for_org(org):
    """(member_id, encrypted blob) rows for every active member of one organization only."""
    return list(
        FaceTemplate.objects.filter(member__organization=org, member__is_active=True)
        .values_list("member_id", "embedding_enc")
    )


def signature_for_org(org) -> tuple[int, int]:
    """(count, max id) of active templates: a cheap fingerprint that changes whenever the set changes."""
    from django.db.models import Count, Max

    agg = FaceTemplate.objects.filter(member__organization=org, member__is_active=True).aggregate(
        n=Count("id"), top=Max("id")
    )
    return agg["n"], agg["top"] or 0
