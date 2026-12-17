from apps.organizations.models import Organization


def get_by_id(org_id: int) -> Organization | None:
    return Organization.objects.filter(pk=org_id).first()


def slug_exists(slug: str) -> bool:
    return Organization.objects.filter(slug=slug).exists()


def create(**fields) -> Organization:
    return Organization.objects.create(**fields)


def save(org: Organization, **fields) -> Organization:
    for key, value in fields.items():
        setattr(org, key, value)
    org.save()
    return org
