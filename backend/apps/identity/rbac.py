"""Fail-closed RBAC helpers. Permission records are provisioned separately."""
from rest_framework.permissions import BasePermission
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType

from .models import AuditLog, RolePermission, UserProfile


def get_user_permissions(user):
    if not user or not getattr(user, "is_authenticated", False) or not user.is_active:
        return frozenset()
    profile = UserProfile.objects.select_related("role").filter(user_id=user.pk).first()
    if not profile or not profile.role.is_active:
        return frozenset()
    return frozenset(
        RolePermission.objects.filter(role_id=profile.role_id)
        .values_list("permission__code", flat=True)
    )


def has_lab_permission(user, code):
    return bool(code and code in get_user_permissions(user))


class HasLabPermission(BasePermission):
    """Set view.permission_codes to a string or tuple; tuples mean any-of."""
    message = "Bạn không có quyền thực hiện thao tác này."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        codes = getattr(view, "permission_codes", ())
        permission_map = getattr(view, "permission_map", None)
        if permission_map is not None:
            codes = permission_map.get(request.method.upper(), ())
        if isinstance(codes, str):
            codes = (codes,)
        if not codes:
            return False
        granted = get_user_permissions(user)
        if any(code in granted for code in codes):
            return True
        if not user.is_superuser:
            return False
        reason = request.headers.get("X-Emergency-Reason", "").strip()
        if reason not in {"incident_response", "account_recovery", "security_event"}:
            return False
        try:
            target_id = getattr(view, "kwargs", {}).get("user_id", getattr(view, "kwargs", {}).get("pk", ""))
            target_content_type = (
                ContentType.objects.get_for_model(get_user_model())
                if getattr(view, "kwargs", {}).get("user_id")
                else None
            )
            AuditLog.objects.create(
                actor=user,
                action="identity.rbac.emergency_bypass",
                content_type=target_content_type,
                object_id=str(target_id),
                after_data={
                    "method": request.method,
                    "path": request.path[:500],
                    "required_permissions": list(codes),
                    "reason_code": reason,
                },
                ip_address=(request.META.get("REMOTE_ADDR") or None),
            )
        except Exception:
            return False
        return True
