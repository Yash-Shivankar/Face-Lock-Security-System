from django.urls import path

from apps.members.controllers.member_controller import MemberDetailController, MemberListController

urlpatterns = [
    path("", MemberListController.as_view()),
    path("<int:member_id>/", MemberDetailController.as_view()),
]
