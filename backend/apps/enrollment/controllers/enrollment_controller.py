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


class EnrolLinkCreateController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request, member_id):
        org = request.user.organization
        member = member_service.get_or_404(org, member_id)
        return Response(enrollment_service.make_enrol_link(org, request.user, member))


class SelfEnrolController(APIView):
    """Public (the link is the credential): the member opens it on their own device."""

    permission_classes = []
    authentication_classes = []
    throttle_scope = "enroll"

    def get(self, request, token):
        m = enrollment_service.resolve_enrol_link(token)
        return Response({"full_name": m.full_name, "member_no": m.member_no, "organization": m.organization.name})

    def post(self, request, token):
        n = enrollment_service.self_enroll(token, bool(request.data.get("consent")), request.data.get("images", []))
        return Response({"templates": n})
