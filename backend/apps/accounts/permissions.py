from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Role


class IsStrictAdmin(BasePermission):
    """Strictly requires Administrator role (or superuser) — excludes staff and manager."""

    message = "Administrator privileges are required for this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_superuser or user.role == Role.ADMIN))


class IsAdminRole(BasePermission):
    """Requires Administrator or Store Manager role."""

    message = "Administrator or store manager privileges are required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin_role)


class IsStaffRole(BasePermission):
    """Allows Staff, Store Manager, and Administrator roles."""

    message = "Staff privileges are required."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_staff_role)


class IsOwnerOrAdmin(BasePermission):
    message = "You do not have permission to access this resource."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_admin_role:
            return True
        owner = getattr(obj, "user", None)
        return owner == user


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.is_admin_role)
