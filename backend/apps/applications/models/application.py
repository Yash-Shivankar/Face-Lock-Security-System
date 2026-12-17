from django.db import models


class Application(models.Model):
    """Another app (e.g. a Healthcare portal) that uses FaceLock as its security gate."""

    class Mode(models.TextChoices):
        INHERIT = "inherit", "Use the organization's unlock mode"
        FACE = "face", "Face only"
        CARD = "card", "ID card only"
        BOTH = "both", "Face and ID card"

    class Trust(models.TextChoices):
        LOW = "low", "Low (card only is enough)"
        MEDIUM = "medium", "Medium (live face)"
        HIGH = "high", "High (card + live face)"

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="applications")
    name = models.CharField(max_length=120)
    client_id = models.CharField(max_length=64, unique=True)
    # Only a SHA-256 hash is stored; the secret is shown once when created or rotated.
    client_secret_hash = models.CharField(max_length=64, blank=True)
    is_confidential = models.BooleanField(default=True, help_text="Server-side app with a secret; browser-only apps use PKCE")
    redirect_uris = models.JSONField(default=list)
    unlock_mode = models.CharField(max_length=8, choices=Mode.choices, default=Mode.INHERIT)
    min_trust = models.CharField(max_length=8, choices=Trust.choices, default=Trust.MEDIUM)
    allow_all_members = models.BooleanField(default=True)
    allowed_members = models.ManyToManyField("members.Member", blank=True, related_name="allowed_applications")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
