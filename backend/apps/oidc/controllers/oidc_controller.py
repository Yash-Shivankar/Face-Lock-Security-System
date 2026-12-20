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


def _basic_credentials(request):
    """Returns (credentials | None, error response | None) from an HTTP Basic header."""
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Basic "):
        return None, None
    try:
        cid, _, secret = base64.b64decode(header[6:]).decode().partition(":")
        return (unquote(cid), unquote(secret)), None
    except Exception:
        return None, _err(OidcError("invalid_client", "Malformed Basic credentials", 401))


class TokenController(_Public):
    throttle_scope = "verify"

    def post(self, request):
        basic, bad = _basic_credentials(request)
        if bad:
            return bad
        try:
            resp = Response(oidc_service.exchange(request.data, basic))
        except OidcError as e:
            resp = _err(e)
        resp["Cache-Control"] = "no-store"
        return resp


class IntrospectController(_Public):
    throttle_scope = "verify"

    def post(self, request):
        basic, bad = _basic_credentials(request)
        if bad:
            return bad
        try:
            resp = Response(oidc_service.introspect(request.data, basic))
        except OidcError as e:
            resp = _err(e)
        resp["Cache-Control"] = "no-store"
        return resp


class GateCheckController(_Public):
    """Forward-auth endpoint for reverse proxies. 200 + identity headers = allow; 401/403 = block."""

    def get(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        token = header[7:] if header.startswith("Bearer ") else request.COOKIES.get("facelock_token", "")
        try:
            info = oidc_service.gate_check(token, request.query_params.get("min_trust", ""))
        except OidcError as e:
            return _err(e)
        resp = Response({"allowed": True})
        resp["X-FaceLock-Sub"] = info["sub"]
        resp["X-FaceLock-Org"] = info["org"]
        resp["X-FaceLock-Trust"] = info.get("acr") or ""
        resp["Cache-Control"] = "no-store"
        return resp


class UserInfoController(_Public):
    def get(self, request):
        header = request.META.get("HTTP_AUTHORIZATION", "")
        try:
            return Response(oidc_service.userinfo(header[7:] if header.startswith("Bearer ") else ""))
        except OidcError as e:
            return _err(e)
