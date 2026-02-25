from rest_framework import permissions
from accounts.models import User


class IsRole(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        allowed = getattr(view, 'allowed_roles', None)
        if allowed is None:
            return False
        return request.user.role in allowed


class IsITAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == User.Role.IT_ADMIN)
