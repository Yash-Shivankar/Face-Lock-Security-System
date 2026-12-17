from django.urls import path

from apps.enrollment.controllers.enrollment_controller import EnrollController

urlpatterns = [path("<int:member_id>/", EnrollController.as_view())]
