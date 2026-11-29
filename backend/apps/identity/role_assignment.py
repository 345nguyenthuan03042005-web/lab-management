"""Role assignment policy/service. No lifecycle or role-scope schema is assumed."""
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .audit_events import IDENTITY_AUDIT_EVENTS
from .models import AuditLog, Role, RolePermission, UserProfile
from .permission_catalog import sensitivity_for
from .role_assignment_policy import assignment_denial

User = get_user_model()


def assign_role(*, actor, target_id, role_id, remote_addr=None):
    """Assign to an already active/profiled user; never approves or activates accounts."""
    if not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied("Tài khoản thực hiện không hoạt động.")
    with transaction.atomic():
        # Lock users in stable PK order to reduce cross-assignment deadlocks.
        locked_users = {
            user.pk: user
            for user in User.objects.select_for_update().filter(pk__in=sorted({actor.pk, target_id})).order_by("pk")
        }
        target = locked_users.get(target_id)
        locked_actor = locked_users.get(actor.pk)
        if target is None:
            raise NotFound("Không tìm thấy tài khoản.")
        if locked_actor is None or not locked_actor.is_active:
            raise PermissionDenied("Tài khoản thực hiện không hoạt động.")
        if target.pk == locked_actor.pk:
            raise PermissionDenied("Không được tự gán vai trò cho chính mình.")
        if target.is_superuser:
            raise PermissionDenied("Không thể thay đổi vai trò của tài khoản quản trị đặc biệt.")
        if not target.is_active:
            raise PermissionDenied("Không thể gán vai trò hoặc kích hoạt tài khoản chưa hoạt động.")

        profiles = {
            profile.user_id: profile
            for profile in UserProfile.objects.select_for_update().filter(
                user_id__in=sorted({actor.pk, target.pk})
            ).order_by("user_id")
        }
        actor_profile = profiles.get(actor.pk)
        target_profile = profiles.get(target.pk)
        if (actor_profile is None or not actor_profile.role.is_active) and not locked_actor.is_superuser:
            raise PermissionDenied("Tài khoản thực hiện chưa có hồ sơ và vai trò đang hoạt động.")
        if target_profile is None:
            raise PermissionDenied("Tài khoản đích chưa có hồ sơ; cần quy trình phê duyệt riêng.")

        role_ids = {role_id}
        if actor_profile is not None:
            role_ids.add(actor_profile.role_id)
        role_ids.add(target_profile.role_id)
        locked_roles = {
            item.pk: item
            for item in Role.objects.select_for_update().filter(pk__in=sorted(role_ids)).order_by("pk")
        }
        actor_role = locked_roles.get(actor_profile.role_id) if actor_profile is not None else None
        role = locked_roles.get(role_id)
        previous_target_role = locked_roles.get(target_profile.role_id)
        if role is None:
            raise ValidationError({"role_id": "Vai trò không tồn tại."})
        if not role.is_active:
            raise ValidationError({"role_id": "Vai trò đã ngừng hoạt động."})
        if (actor_role is None or not actor_role.is_active) and not locked_actor.is_superuser:
            raise PermissionDenied("Vai trò của tài khoản thực hiện không hoạt động.")

        role_links = list(
            RolePermission.objects.select_for_update()
            .filter(role_id__in=sorted(role_ids))
            .select_related("permission")
            .order_by("role_id", "permission_id")
        )
        actor_codes = {
            link.permission.code for link in role_links
            if actor_role is not None and link.role_id == actor_role.pk
        }
        target_codes = {link.permission.code for link in role_links if link.role_id == role.pk}
        # Unknown catalog entries and ADMIN/PRIVILEGED permissions are never assignable by a non-superuser.
        denial = assignment_denial(
            actor_is_superuser=locked_actor.is_superuser,
            actor_has_permission="identity.users.assign_role" in actor_codes,
            actor_is_staff=locked_actor.is_staff,
            target_is_superuser=target.is_superuser,
            target_is_staff=target.is_staff,
            is_self=locked_actor.pk == target.pk,
            target_sensitivities=(sensitivity_for(code) for code in target_codes),
            target_is_active=target.is_active,
            target_has_profile=target_profile is not None,
        )
        if denial:
            messages = {
                "self_assignment": "Không được tự gán vai trò cho chính mình.",
                "special_target": "Không có chính sách đã phê duyệt cho tài khoản quản trị đặc biệt.",
                "target_not_ready": "Tài khoản đích chưa hoạt động hoặc chưa có hồ sơ; cần quy trình phê duyệt riêng.",
                "missing_permission": "Bạn không có quyền gán vai trò.",
                "sensitive_role": "Không thể gán vai trò có quyền nhạy cảm hoặc chưa được phân loại.",
                "scope_unavailable": "BLOCKED_BY_SCHEMA_OR_POLICY: chưa có mã vai trò và phạm vi gán được phê duyệt.",
            }
            raise PermissionDenied(messages[denial])

        before = {
            "role_id": target_profile.role_id,
            "role_name": previous_target_role.name if previous_target_role else None,
        }
        action = "identity.user.role_changed" if target_profile.role_id != role.pk else "identity.user.role_assigned"
        if action not in IDENTITY_AUDIT_EVENTS:
            raise RuntimeError("Missing audit event definition.")
        target_profile.role = role
        target_profile.save(update_fields=["role", "updated_at"])
        AuditLog.objects.create(
            actor=locked_actor,
            action=action,
            content_type=ContentType.objects.get_for_model(User),
            object_id=str(target.pk),
            before_data={"role": before},
            after_data={
                "role": {"role_id": role.pk, "role_name": role.name},
                "reason_code": "role_assignment",
                "result": "success",
            },
            ip_address=remote_addr or None,
        )
    return target, target_profile
