from django.urls import path

from apps.members.controllers.member_controller import (
    MemberDetailController,
    MemberImportController,
    MemberListController,
)

urlpatterns = [
    path("import/", MemberImportController.as_view()),
    path("", MemberListController.as_view()),
    path("<int:member_id>/", MemberDetailController.as_view()),
]
