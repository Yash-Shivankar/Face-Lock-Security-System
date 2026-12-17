from django.db import models


class AccessEvent(models.Model):
    class Result(models.TextChoices):
        GRANTED = "granted"
        DENIED = "denied"

    organization = models.ForeignKey("organizations.Organization", on_delete=models.CASCADE, related_name="events")
    member = models.ForeignKey("members.Member", null=True, blank=True, on_delete=models.SET_NULL)
    application = models.ForeignKey("applications.Application", null=True, blank=True, on_delete=models.SET_NULL)
    method = models.CharField(max_length=8)  # face | card | both
    result = models.CharField(max_length=8, choices=Result.choices)
    trust = models.CharField(max_length=8, default="none")  # high | medium | low | none
    score = models.FloatField(null=True, blank=True)
    reason = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "-created_at"], name="event_org_time_idx")]
