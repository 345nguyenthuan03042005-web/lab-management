"""Pure role assignment authorization rules, independent of persistence."""
from .permission_catalog import Sensitivity


def assignment_denial(*, actor_is_superuser, actor_has_permission, actor_is_staff,
                      target_is_superuser, target_is_staff, is_self, target_sensitivities,
                      target_is_active, target_has_profile):
    if is_self:
        return "self_assignment"
    if target_is_superuser:
        return "special_target"
    if not target_is_active or not target_has_profile:
        return "target_not_ready"
    if actor_is_superuser:
        return None
    if actor_is_staff or target_is_staff:
        return "special_target"
    if not actor_has_permission:
        return "missing_permission"
    if any(item is not Sensitivity.STANDARD for item in target_sensitivities):
        return "sensitive_role"
    return "scope_unavailable"
