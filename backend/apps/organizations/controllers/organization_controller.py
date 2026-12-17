from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.organizations.serializers.organization_serializers import OrganizationSerializer
from apps.organizations.services import organization_service
from core.exceptions import ForbiddenError


class OrganizationController(APIView):
    def get_permissions(self):
        return [IsOrgAdmin()] if self.request.method != "GET" else super().get_permissions()

    def get(self, request):
        if not request.user.organization_id:
            raise ForbiddenError("User has no organization")
        return Response(OrganizationSerializer(request.user.organization).data)

    def patch(self, request):
        ser = OrganizationSerializer(request.user.organization, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        org = organization_service.update_settings(request.user.organization, request.user, **ser.validated_data)
        return Response(OrganizationSerializer(org).data)
