from rest_framework.permissions import BasePermission


def has_role(user, roles):
    return bool(user and user.is_authenticated and getattr(user, "role", None) in roles)


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, {"admin"})


class IsAnalystOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, {"analyst", "admin"})


class IsViewerOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.method in {"GET", "HEAD", "OPTIONS"} or has_role(request.user, {"analyst", "admin"})
