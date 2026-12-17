from urllib.parse import urlparse

from rest_framework import serializers

from apps.applications.models import Application

LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}


def validate_redirect_uri(uri: str) -> str:
    p = urlparse(uri)
    if p.fragment:
        raise serializers.ValidationError("Redirect URLs must not contain a #fragment")
    if p.scheme == "https" and p.netloc:
        return uri
    if p.scheme == "http" and p.hostname in {"localhost", "127.0.0.1", "::1"}:
        return uri  # plain http is only allowed for local development
    raise serializers.ValidationError(f"{uri}: use https (http is only allowed for localhost)")


class ApplicationSerializer(serializers.ModelSerializer):
    allowed_member_ids = serializers.ListField(child=serializers.IntegerField(), required=False, write_only=True)
    allowed_members = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id", "name", "client_id", "is_confidential", "redirect_uris", "unlock_mode", "min_trust",
            "allow_all_members", "allowed_member_ids", "allowed_members", "is_active", "created_at",
        ]
        read_only_fields = ["id", "client_id", "created_at"]

    def validate_redirect_uris(self, value):
        if not isinstance(value, list) or not value or len(value) > 10:
            raise serializers.ValidationError("Give between 1 and 10 redirect URLs")
        return [validate_redirect_uri(str(u).strip()) for u in value]

    def get_allowed_members(self, obj):
        return [{"id": m.id, "member_no": m.member_no, "full_name": m.full_name} for m in obj.allowed_members.all()]
