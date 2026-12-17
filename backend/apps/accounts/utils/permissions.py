from rest_framework.permissions import BasePermission


class IsOrgAdmin(BasePermission):
    """Admin of an organization. Every tenant query must still filter by request.user.organization."""

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.organization_id and u.role == "admin")


class HasOrganization(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.organization_id)
