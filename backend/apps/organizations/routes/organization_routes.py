from django.urls import path

from apps.organizations.controllers.organization_controller import OrganizationController

urlpatterns = [path("", OrganizationController.as_view())]
