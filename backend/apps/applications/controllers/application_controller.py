from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.applications.repositories import application_repository as repo
from apps.applications.serializers.application_serializers import ApplicationSerializer
from apps.applications.services import application_service as svc


class ApplicationListController(APIView):
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        return Response(ApplicationSerializer(repo.list_for_org(request.user.organization), many=True).data)

    def post(self, request):
        ser = ApplicationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        app, secret = svc.create_app(request.user.organization, request.user, dict(ser.validated_data))
        body = ApplicationSerializer(app).data
        body["client_secret"] = secret  # shown once
        return Response(body, status=status.HTTP_201_CREATED)


class ApplicationDetailController(APIView):
    permission_classes = [IsOrgAdmin]

    def get(self, request, app_id):
        return Response(ApplicationSerializer(svc.get_or_404(request.user.organization, app_id)).data)

    def patch(self, request, app_id):
        org = request.user.organization
        app = svc.get_or_404(org, app_id)
        ser = ApplicationSerializer(app, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        data = dict(ser.validated_data)
        data.pop("is_confidential", None)  # changing client type would orphan or expose the secret
        return Response(ApplicationSerializer(svc.update_app(org, request.user, app, data)).data)

    def delete(self, request, app_id):
        org = request.user.organization
        svc.delete_app(org, request.user, svc.get_or_404(org, app_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


class RotateSecretController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request, app_id):
        org = request.user.organization
        return Response({"client_secret": svc.rotate_secret(org, request.user, svc.get_or_404(org, app_id))})
