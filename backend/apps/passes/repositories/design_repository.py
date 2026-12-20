from apps.passes.models import CardDesign


def get_or_create(org) -> CardDesign:
    design, _ = CardDesign.objects.get_or_create(organization=org)
    return design


def save(design: CardDesign, **fields) -> CardDesign:
    for k, v in fields.items():
        setattr(design, k, v)
    design.save()
    return design
