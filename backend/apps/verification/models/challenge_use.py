from django.db import models


class ChallengeUse(models.Model):
    """A liveness challenge that has been spent. A unique nonce makes replay impossible across workers."""

    nonce = models.CharField(max_length=64, unique=True)
    used_at = models.DateTimeField(auto_now_add=True, db_index=True)
