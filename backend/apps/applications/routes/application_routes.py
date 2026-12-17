from django.urls import path

from apps.applications.controllers.application_controller import (
    ApplicationDetailController,
    ApplicationListController,
    RotateSecretController,
)

urlpatterns = [
    path("", ApplicationListController.as_view()),
    path("<int:app_id>/", ApplicationDetailController.as_view()),
    path("<int:app_id>/rotate-secret/", RotateSecretController.as_view()),
]
