from django.urls import path

from apps.audit.controllers.audit_controller import AuditListController

urlpatterns = [path("", AuditListController.as_view())]
