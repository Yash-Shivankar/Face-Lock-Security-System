from rest_framework import serializers

from apps.passes.models import CardDesign
from apps.passes.utils.card_design import is_hex

COLOR_FIELDS = ["primary_color", "accent_color", "background_color", "text_color"]


class CardDesignSerializer(serializers.ModelSerializer):
    has_logo = serializers.SerializerMethodField()

    class Meta:
        model = CardDesign
        fields = ["template", *COLOR_FIELDS, "header_text", "card_title", "footer_text", "show_org_name",
                  "show_photo", "show_member_no", "show_expiry", "show_back", "back_text", "has_logo", "updated_at"]
        read_only_fields = ["has_logo", "updated_at"]

    def get_has_logo(self, obj) -> bool:
        return bool(obj.logo_png)

    def validate(self, attrs):
        for f in COLOR_FIELDS:
            if f in attrs and not is_hex(attrs[f]):
                raise serializers.ValidationError({f: "Use a colour like #1a2b3c"})
        return attrs


class PreviewSerializer(serializers.Serializer):
    side = serializers.ChoiceField(choices=["front", "back"], default="front")
    design = serializers.DictField(required=False)


class LogoSerializer(serializers.Serializer):
    logo = serializers.CharField()  # data URL or bare base64
