from django.http import HttpResponse
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.members.services import member_service
from apps.passes.services import card_service


class IssueCardController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request, member_id):
        org = request.user.organization
        member = member_service.get_or_404(org, member_id)
        png = card_service.issue_card(org, request.user, member, request.data.get("portrait"))
        resp = HttpResponse(png, content_type="image/png")
        resp["Content-Disposition"] = f'inline; filename="card-{member.member_no}.png"'
        return resp


class RevokeCardController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request, member_id):
        org = request.user.organization
        member = member_service.get_or_404(org, member_id)
        return Response({"revoked": card_service.revoke_cards(org, request.user, member)})
