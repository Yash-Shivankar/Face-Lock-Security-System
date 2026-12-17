from rest_framework import serializers


class UserSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    role = serializers.CharField()
    organization_id = serializers.IntegerField(allow_null=True)
    organization_name = serializers.SerializerMethodField()
    account_type = serializers.SerializerMethodField()
    member_id = serializers.SerializerMethodField()

    def get_organization_name(self, obj):
        return obj.organization.name if obj.organization_id else None

    def get_account_type(self, obj):
        return obj.organization.kind if obj.organization_id else None

    def get_member_id(self, obj):
        m = getattr(obj, "member_profile", None)
        return m.id if m else None
