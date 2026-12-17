from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Organization admin"
        OPERATOR = "operator", "Operator (scan station)"

    # Tenant-aware from day one: v1 uses one organization, v2 opens registration.
    organization = models.ForeignKey(
        "organizations.Organization", null=True, blank=True, on_delete=models.CASCADE, related_name="users"
    )
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.OPERATOR)
