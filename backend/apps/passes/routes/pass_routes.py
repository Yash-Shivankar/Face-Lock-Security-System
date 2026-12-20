from django.urls import path

from apps.passes.controllers.design_controller import DesignController, LogoController, PreviewController
from apps.passes.controllers.pass_controller import IssueCardController, RevokeCardController

urlpatterns = [
    path("design/", DesignController.as_view()),
    path("design/logo/", LogoController.as_view()),
    path("design/preview/", PreviewController.as_view()),
    path("<int:member_id>/issue/", IssueCardController.as_view()),
    path("<int:member_id>/revoke/", RevokeCardController.as_view()),
]
