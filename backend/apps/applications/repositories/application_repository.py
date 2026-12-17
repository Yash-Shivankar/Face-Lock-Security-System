from apps.applications.models import Application


def list_for_org(org):
    return Application.objects.filter(organization=org).prefetch_related("allowed_members")


def get(org, app_id: int) -> Application | None:
    return Application.objects.filter(organization=org, pk=app_id).first()


def get_active_by_client_id(client_id: str) -> Application | None:
    """Global lookup: the client_id is what tells FaceLock which organization a sign-in belongs to."""
    if not client_id:
        return None
    return Application.objects.select_related("organization").filter(client_id=client_id, is_active=True).first()


def create(org, **fields) -> Application:
    return Application.objects.create(organization=org, **fields)


def save(app: Application, **fields) -> Application:
    for k, v in fields.items():
        setattr(app, k, v)
    app.save()
    return app


def set_allowed_members(app: Application, members) -> None:
    app.allowed_members.set(members)


def is_member_allowed(app: Application, member) -> bool:
    return app.allow_all_members or app.allowed_members.filter(pk=member.pk).exists()


def delete(app: Application) -> None:
    app.delete()
