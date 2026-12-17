from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.enrollment.services import enrollment_service
from apps.members.services import member_service


class EnrollController(APIView):
    permission_classes = [IsOrgAdmin]
    throttle_scope = "enroll"

    def post(self, request, member_id):
        org = request.user.organization
        member = member_service.get_or_404(org, member_id)
        count = enrollment_service.enroll(
            org, request.user, member, request.data.get("images", []), replace=bool(request.data.get("replace", True))
        )
        return Response({"member_id": member.id, "templates": count})

    def delete(self, request, member_id):
        org = request.user.organization
        member = member_service.get_or_404(org, member_id)
        return Response({"deleted": enrollment_service.delete_biometrics(org, request.user, member)})
