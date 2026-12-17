from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.utils.permissions import IsOrgAdmin
from apps.audit.repositories import audit_repository


class AuditListController(APIView):
    permission_classes = [IsOrgAdmin]

    def get(self, request):
        rows = audit_repository.list_for_org(request.user.organization)
        return Response([
            {"id": r.id, "action": r.action, "actor": r.actor.username if r.actor else None,
             "detail": r.detail, "created_at": r.created_at}
            for r in rows
        ])
