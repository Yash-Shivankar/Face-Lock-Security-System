import uuid

from django.conf import settings
from django.db import models


class Member(models.Model):
    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="members")
    # Personal accounts: the single member is the account holder, linked to their login.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="member_profile"
    )
    # Stable, opaque id given to other applications (OIDC "sub"); never exposes the database id.
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    member_no = models.CharField(max_length=40)
    full_name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    consent_at = models.DateTimeField(null=True, blank=True, help_text="When the person agreed to biometric processing")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "member_no"], name="uniq_member_no_per_org")]
        ordering = ["member_no"]

    def __str__(self):
        return f"{self.member_no} {self.full_name}"
