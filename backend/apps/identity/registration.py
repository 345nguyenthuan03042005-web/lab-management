from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework.exceptions import APIException, ValidationError

from .models import AuditLog, Permission, Role, RolePermission, UserProfile
from .permission_catalog import MEMBER_PERMISSION_CODES, PERMISSION_BY_CODE, Sensitivity


MEMBER_ROLE_NAME = "Thành viên LabSpace"
MEMBER_ROLE_DESCRIPTION = "Vai trò tự đăng ký sau khi xác thực email."


def create_verified_member(record):
    users = get_user_model().objects
    values = record.payload
    username = values["username"]
    identity = Q(username__iexact=username) | Q(email__iexact=record.email)
    duplicate_message = "Tên đăng nhập hoặc email đã được sử dụng. Vui lòng đăng ký lại."
    if users.filter(identity).exists():
        raise ValidationError({"detail": duplicate_message})
    try:
        with transaction.atomic():
            user = users.create(
                username=username,
                email=record.email,
                first_name=values["first_name"],
                last_name=values["last_name"],
                password=values["password"],
                is_active=False,
            )
    except IntegrityError:
        if users.filter(identity).exists():
            raise ValidationError({"detail": duplicate_message})
        raise
    activate_verified_member(user)
    return user


def activate_verified_member(user):
    if any(PERMISSION_BY_CODE[code].sensitivity != Sensitivity.STANDARD for code in MEMBER_PERMISSION_CODES):
        raise APIException("Quyền mặc định của thành viên chưa được cấu hình đúng.")

    role, _ = Role.objects.select_for_update().get_or_create(
        name=MEMBER_ROLE_NAME,
        defaults={"description": MEMBER_ROLE_DESCRIPTION},
    )
    granted = set(role.permissions.values_list("code", flat=True))
    if not role.is_active or role.description != MEMBER_ROLE_DESCRIPTION or granted - MEMBER_PERMISSION_CODES:
        raise APIException("Vai trò thành viên chưa được cấu hình đúng. Vui lòng liên hệ quản trị viên.")

    for code in sorted(MEMBER_PERMISSION_CODES - granted):
        definition = PERMISSION_BY_CODE[code]
        permission, _ = Permission.objects.get_or_create(
            code=code,
            defaults={
                "name": definition.name,
                "description": definition.description,
                "module": definition.module,
            },
        )
        RolePermission.objects.create(role=role, permission=permission)

    UserProfile.objects.create(user=user, role=role, full_name=user.get_full_name())
    user.is_active = True
    user.save(update_fields=["is_active"])
    AuditLog.objects.create(
        action="identity.user.otp_verified",
        content_type=ContentType.objects.get_for_model(user),
        object_id=str(user.pk),
        after_data={"is_active": True, "role_id": role.pk},
    )
