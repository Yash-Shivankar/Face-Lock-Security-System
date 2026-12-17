import base64
from urllib.parse import unquote, urlencode

from django.conf import settings
from django.http import HttpResponseRedirect
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.oidc.services import oidc_service
from apps.oidc.services.oidc_service import OidcError
from apps.oidc.utils import keys


class _Public(APIView):
    permission_classes = []
    authentication_classes = []


def _err(e: OidcError) -> Response:
    resp = Response(e.as_dict(), status=e.status)
    if e.status == 401:
        resp["WWW-Authenticate"] = 'Bearer error="invalid_token"' if e.error == "invalid_token" else "Basic"
    return resp


class DiscoveryController(_Public):
    def get(self, request):
        return Response(oidc_service.discovery())


class JwksController(_Public):
    def get(self, request):
        return Response({"keys": [keys.public_jwk()]})


class AuthorizeRedirectController(_Public):
    """Standard OIDC entry point: forwards the browser to FaceLock's React sign-in screen."""

    def get(self, request):
        return HttpResponseRedirect(f"{settings.FACELOCK_OIDC['FRONTEND_URL']}/authorize?{urlencode(request.GET)}")


class AuthorizeInfoController(_Public):
    throttle_scope = "verify"

    def get(self, request):
        try:
            return Response(oidc_service.describe(request.query_params))
        except OidcError as e:
            return _err(e)


class AuthorizeChallengeController(_Public):
    throttle_scope = "verify"

    def post(self, request):
        try:
            return Response(oidc_service.issue_challenge(request.data.get("params", {})))
        except OidcError as e:
            return _err(e)


class AuthorizeController(_Public):
    """The sign-in screen posts the camera frames / card here; returns where to send the browser."""

    throttle_scope = "verify"

    def post(self, request):
        d = request.data
        try:
            return Response(oidc_service.authorize(
                d.get("params", {}), qr_token=d.get("qr_token"), card_image_b64=d.get("card_image"),
                frames_b64=d.get("frames"), challenge_id=d.get("challenge_id"),
            ))
        except OidcError as e:
            return _err(e)


class TokenController(_Public):
    throttle_scope = "verify"

    def post(self, request):
        basic = None
        header = request.META.get("HTTP_AUTHORIZATION", "")
        if header.startswith("Basic "):
            try:
                cid, _, secret = base64.b64decode(header[6:]).decode().partition(":")
                basic = (unquote(cid), unquote(secret))
            except Exception:
                return _err(OidcError("invalid_client", "Malformed Basic credentials", 401))
        try:
            resp = Response(oidc_service.exchange(request.data, basic))
        except OidcError as e:
            resp = _err(e)
        resp["Cache-Control"] = "no-store"
        return resp


class UserInfoController(_Public):
    def get(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        try:
            return Response(oidc_service.userinfo(header[7:] if header.startswith("Bearer ") else ""))
        except OidcError as e:
            return _err(e)
