from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.serializers.auth_serializers import UserSerializer
from apps.accounts.serializers.register_serializers import RegisterOrganizationSerializer, RegisterPersonalSerializer
from apps.accounts.services import registration_service


def _tokens(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"access": str(refresh.access_token), "refresh": str(refresh), "user": UserSerializer(user).data}


class RegisterPersonalController(APIView):
    permission_classes = []
    authentication_classes = []
    throttle_scope = "register"

    def post(self, request):
        ser = RegisterPersonalSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = registration_service.register_personal(ser.validated_data)
        return Response(_tokens(user), status=status.HTTP_201_CREATED)


class RegisterOrganizationController(APIView):
    permission_classes = []
    authentication_classes = []
    throttle_scope = "register"

    def post(self, request):
        ser = RegisterOrganizationSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = registration_service.register_organization(ser.validated_data)
        return Response(_tokens(user), status=status.HTTP_201_CREATED)
