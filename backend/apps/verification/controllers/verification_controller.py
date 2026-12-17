from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import HasOrganization
from apps.verification.services import liveness_service, verification_service


class ChallengeController(APIView):
    permission_classes = [HasOrganization]
    throttle_scope = "verify"

    def post(self, request):
        return Response(liveness_service.issue_challenge(request.user.organization))


class VerifyController(APIView):
    permission_classes = [HasOrganization]
    throttle_scope = "verify"

    def post(self, request):
        d = request.data
        result = verification_service.verify(
            request.user.organization,
            qr_token=d.get("qr_token"),
            card_image_b64=d.get("card_image"),
            frames_b64=d.get("frames"),
            challenge_id=d.get("challenge_id"),
        )
        return Response(result)
