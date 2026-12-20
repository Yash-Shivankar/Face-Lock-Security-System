from django.urls import path

from apps.oidc.controllers import oidc_controller as c

# Standard OIDC endpoints (used by other applications)
oidc_urlpatterns = [
    path("authorize", c.AuthorizeRedirectController.as_view()),
    path("token", c.TokenController.as_view()),
    path("introspect", c.IntrospectController.as_view()),
    path("userinfo", c.UserInfoController.as_view()),
    path("jwks.json", c.JwksController.as_view()),
]

# Endpoints used by FaceLock's own sign-in screen
api_urlpatterns = [
    path("info/", c.AuthorizeInfoController.as_view()),
    path("challenge/", c.AuthorizeChallengeController.as_view()),
    path("", c.AuthorizeController.as_view()),
]
