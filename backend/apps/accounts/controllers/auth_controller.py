from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.serializers.auth_serializers import UserSerializer


class LoginController(TokenObtainPairView):
    throttle_scope = "login"
    permission_classes = []
    authentication_classes = []


class RefreshController(TokenRefreshView):
    permission_classes = []
    authentication_classes = []


class MeController(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)
