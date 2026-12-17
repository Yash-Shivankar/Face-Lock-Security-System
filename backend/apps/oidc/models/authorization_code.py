from django.db import models


class AuthorizationCode(models.Model):
    """One-time code handed to the app after a successful face/card unlock (OAuth2 authorization-code flow)."""

    code_hash = models.CharField(max_length=64, unique=True)  # the code itself is never stored
    application = models.ForeignKey("applications.Application", on_delete=models.CASCADE)
    member = models.ForeignKey("members.Member", on_delete=models.CASCADE)
    redirect_uri = models.TextField()
    scope = models.CharField(max_length=200, default="openid")
    nonce = models.CharField(max_length=200, blank=True)
    code_challenge = models.CharField(max_length=128, blank=True)
    trust = models.CharField(max_length=8)
    amr = models.JSONField(default=list)
    auth_time = models.DateTimeField()
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
