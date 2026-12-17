import uuid

from django.db import models


class IdCard(models.Model):
    member = models.ForeignKey("members.Member", on_delete=models.CASCADE, related_name="cards")
    jti = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
