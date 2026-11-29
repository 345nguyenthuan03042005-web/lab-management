"""Stable audit action identifiers; definitions do not imply runtime emission."""

IDENTITY_AUDIT_EVENTS = frozenset({
    "identity.user.registered",
    "identity.user.otp_verified",
    "identity.user.approved",
    "identity.user.rejected",
    "identity.user.role_assigned",
    "identity.user.role_changed",
    "identity.user.disabled",
    "identity.user.reactivated",
    "identity.rbac.emergency_bypass",
    "identity.permission.provisioned",
    "identity.role_permission.provisioned",
    "identity.superuser.bootstrap",
})
