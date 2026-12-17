from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.models import User


class _BaseRegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    email = serializers.EmailField()
    consent = serializers.BooleanField()

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Username already taken")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate_consent(self, value):
        if not value:
            raise serializers.ValidationError("You must agree to biometric processing to register")
        return value


class RegisterPersonalSerializer(_BaseRegisterSerializer):
    full_name = serializers.CharField(max_length=200)


class RegisterOrganizationSerializer(_BaseRegisterSerializer):
    organization_name = serializers.CharField(max_length=200)
    admin_full_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
