from django.conf import settings
from django.db import models


class Organization(models.Model):
    class Kind(models.TextChoices):
        ORGANIZATION = "organization", "Organization (many members, issues ID cards)"
        PERSONAL = "personal", "Personal (one person protecting their own apps)"

    class UnlockMode(models.TextChoices):
        FACE = "face", "Face only"
        CARD = "card", "ID card only"
        BOTH = "both", "Face and ID card (strongest)"

    kind = models.CharField(max_length=14, choices=Kind.choices, default=Kind.ORGANIZATION)
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    unlock_mode = models.CharField(max_length=8, choices=UnlockMode.choices, default=UnlockMode.BOTH)
    match_threshold = models.FloatField(default=settings.FACELOCK["DEFAULT_MATCH_THRESHOLD"])
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def is_personal(self) -> bool:
        return self.kind == self.Kind.PERSONAL

    def __str__(self):
        return self.name
