"""Create a demo organization, an admin and a scan-station operator. Safe to re-run."""
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.accounts.models import User
from apps.organizations.models import Organization


class Command(BaseCommand):
    help = "Create demo organization and users"

    def add_arguments(self, parser):
        parser.add_argument("--org", default="Demo Organization")
        parser.add_argument("--admin-user", default="admin")
        parser.add_argument("--admin-password", required=True)
        parser.add_argument("--operator-user", default="scanner")
        parser.add_argument("--operator-password", required=True)

    def handle(self, *a, **o):
        org, _ = Organization.objects.get_or_create(slug=slugify(o["org"]), defaults={"name": o["org"]})
        for username, pw, role in [
            (o["admin_user"], o["admin_password"], "admin"),
            (o["operator_user"], o["operator_password"], "operator"),
        ]:
            u, created = User.objects.get_or_create(username=username, defaults={"organization": org, "role": role})
            if created:
                u.set_password(pw)
                u.save()
        self.stdout.write(self.style.SUCCESS(f"Organization '{org.name}' ready"))
