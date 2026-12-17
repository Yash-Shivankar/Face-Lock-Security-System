from rest_framework import serializers


class MemberSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    member_no = serializers.CharField(max_length=40)
    full_name = serializers.CharField(max_length=200)
    email = serializers.EmailField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    consent = serializers.BooleanField(write_only=True, required=False, default=False)
    consent_at = serializers.DateTimeField(read_only=True)
    enrolled = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True)

    def get_enrolled(self, obj) -> bool:
        count = getattr(obj, "template_count", None)  # annotated in list queries (avoids N+1)
        return bool(count) if count is not None else obj.templates.exists()
