from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import HasOrganization
from apps.attendance.services import attendance_service
from apps.members.repositories import member_repository


class EventListController(APIView):
    permission_classes = [HasOrganization]

    def get(self, request):
        org = request.user.organization
        summary = attendance_service.last_24h_summary(org)
        summary["members"] = member_repository.count(org)  # one COUNT query instead of the UI downloading the list
        return Response({
            "summary": summary,
            "events": attendance_service.recent_events(org, request.query_params.get("result")),
        })
