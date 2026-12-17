from django.urls import path

from apps.passes.controllers.pass_controller import IssueCardController, RevokeCardController

urlpatterns = [
    path("<int:member_id>/issue/", IssueCardController.as_view()),
    path("<int:member_id>/revoke/", RevokeCardController.as_view()),
]
