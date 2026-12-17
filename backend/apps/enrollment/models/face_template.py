from django.db import models


class FaceTemplate(models.Model):
    """An encrypted face embedding (128 floats). No photo is stored."""

    member = models.ForeignKey("members.Member", on_delete=models.CASCADE, related_name="templates")
    embedding_enc = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)
