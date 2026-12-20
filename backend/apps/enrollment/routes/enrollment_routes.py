from django.urls import path

from apps.enrollment.controllers.enrollment_controller import (
    EnrollController,
    EnrolLinkCreateController,
    SelfEnrolController,
)

urlpatterns = [
    path("self/<str:token>/", SelfEnrolController.as_view()),
    path("<int:member_id>/link/", EnrolLinkCreateController.as_view()),
    path("<int:member_id>/", EnrollController.as_view()),
]
