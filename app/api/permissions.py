from rest_framework.permissions import BasePermission

from api.models import Studio, User


class IsStudioUser(BasePermission):
    """A studio account whose studio has not been suspended."""

    message = "Only active studio accounts can upload movies."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.role == User.Role.STUDIO
            and user.studio_id
            and user.studio.status != Studio.Status.SUSPENDED
        )
