from rest_framework.permissions import BasePermission


class IsSuperAdmin(BasePermission):
    """Faqat super admin: hisoblar, rollar, bo‘lim va lavozimlar."""

    message = "Bu amal faqat super admin uchun."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_superadmin)
