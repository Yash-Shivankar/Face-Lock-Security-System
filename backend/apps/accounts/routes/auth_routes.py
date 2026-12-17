from django.urls import path

from apps.accounts.controllers.auth_controller import LoginController, MeController, RefreshController
from apps.accounts.controllers.register_controller import RegisterOrganizationController, RegisterPersonalController

urlpatterns = [
    path("login/", LoginController.as_view()),
    path("refresh/", RefreshController.as_view()),
    path("me/", MeController.as_view()),
    path("register/personal/", RegisterPersonalController.as_view()),
    path("register/organization/", RegisterOrganizationController.as_view()),
]
