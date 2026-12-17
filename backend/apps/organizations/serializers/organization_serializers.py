from rest_framework import serializers

from apps.organizations.models import Organization


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ["id", "kind", "name", "slug", "unlock_mode", "match_threshold", "created_at"]
        read_only_fields = ["id", "kind", "slug", "created_at"]

    def validate_match_threshold(self, value):
        if not 0.2 <= value <= 0.8:
            raise serializers.ValidationError("Threshold must be between 0.2 and 0.8")
        return value
