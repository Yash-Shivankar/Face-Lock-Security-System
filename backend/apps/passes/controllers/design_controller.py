from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.passes.serializers.design_serializers import CardDesignSerializer, LogoSerializer, PreviewSerializer
from apps.passes.services import design_service


class DesignController(APIView):
    """The signed-in tenant's card design. Org admins and personal accounts both pass IsOrgAdmin."""
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        return Response(CardDesignSerializer(design_service.get_design(request.user.organization)).data)

    def patch(self, request):
        org = request.user.organization
        ser = CardDesignSerializer(design_service.get_design(org), data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        design = design_service.update_design(org, request.user, **ser.validated_data)
        return Response(CardDesignSerializer(design).data)


class LogoController(APIView):
    permission_classes = [IsOrgAdmin]

    def put(self, request):
        ser = LogoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        design = design_service.set_logo(request.user.organization, request.user, ser.validated_data["logo"])
        return Response(CardDesignSerializer(design).data)

    def delete(self, request):
        return Response(CardDesignSerializer(design_service.remove_logo(request.user.organization, request.user)).data)


class PreviewController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request):
        ser = PreviewSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        png = design_service.preview(request.user.organization, ser.validated_data.get("design", {}), ser.validated_data["side"])
        return HttpResponse(png, content_type="image/png")
