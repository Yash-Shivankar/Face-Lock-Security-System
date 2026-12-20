from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import HasOrganization, IsOrgAdmin
from apps.members.repositories import member_repository as repo
from apps.members.serializers.member_serializers import MemberSerializer
from apps.members.services import member_service
from core.utils.pagination import paginate


class MemberListController(APIView):
    def get_permissions(self):
        return [IsOrgAdmin()] if self.request.method == "POST" else [HasOrganization()]

    def get(self, request):
        qs = repo.list_for_org(request.user.organization, request.query_params.get("q", "").strip())
        return Response(paginate(request, qs, MemberSerializer))

    def post(self, request):
        ser = MemberSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        m = member_service.create_member(request.user.organization, request.user, dict(ser.validated_data))
        return Response(MemberSerializer(m).data, status=status.HTTP_201_CREATED)


class MemberDetailController(APIView):
    def get_permissions(self):
        return [HasOrganization()] if self.request.method == "GET" else [IsOrgAdmin()]

    def get(self, request, member_id):
        return Response(MemberSerializer(member_service.get_or_404(request.user.organization, member_id)).data)

    def patch(self, request, member_id):
        member = member_service.get_or_404(request.user.organization, member_id)
        ser = MemberSerializer(member, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        m = member_service.update_member(request.user.organization, request.user, member, dict(ser.validated_data))
        return Response(MemberSerializer(m).data)

    def delete(self, request, member_id):
        member = member_service.get_or_404(request.user.organization, member_id)
        member_service.delete_member(request.user.organization, request.user, member)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberImportController(APIView):
    permission_classes = [IsOrgAdmin]

    def post(self, request):
        text = request.data.get("csv")
        if not isinstance(text, str) or not text.strip():
            return Response({"detail": "Send the file contents as 'csv'", "code": "bad_csv"}, status=400)
        result = member_service.import_members(
            request.user.organization, request.user, text, consent=bool(request.data.get("consent"))
        )
        return Response(result, status=status.HTTP_201_CREATED)
