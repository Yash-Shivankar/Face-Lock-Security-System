from django.urls import path

from apps.verification.controllers.verification_controller import ChallengeController, VerifyController

urlpatterns = [
    path("challenge/", ChallengeController.as_view()),
    path("", VerifyController.as_view()),
]
