from django.urls import path

from apps.attendance.controllers.attendance_controller import EventListController

urlpatterns = [path("", EventListController.as_view())]
