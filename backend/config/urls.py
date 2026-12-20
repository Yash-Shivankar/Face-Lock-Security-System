from django.contrib import admin
from django.urls import include, path

from apps.oidc.controllers.oidc_controller import DiscoveryController, GateCheckController
from apps.oidc.routes.oidc_routes import api_urlpatterns as oidc_api
from apps.oidc.routes.oidc_routes import oidc_urlpatterns

urlpatterns = [
    path("admin/", admin.site.urls),
    path(".well-known/openid-configuration", DiscoveryController.as_view()),
    path("oidc/", include(oidc_urlpatterns)),
    path("gate/check", GateCheckController.as_view()),
    path("api/oidc/authorize/", include(oidc_api)),
    path("api/auth/", include("apps.accounts.routes.auth_routes")),
    path("api/organization/", include("apps.organizations.routes.organization_routes")),
    path("api/members/", include("apps.members.routes.member_routes")),
    path("api/enrollment/", include("apps.enrollment.routes.enrollment_routes")),
    path("api/verify/", include("apps.verification.routes.verification_routes")),
    path("api/cards/", include("apps.passes.routes.pass_routes")),
    path("api/access-events/", include("apps.attendance.routes.attendance_routes")),
    path("api/audit/", include("apps.audit.routes.audit_routes")),
    path("api/applications/", include("apps.applications.routes.application_routes")),
]
