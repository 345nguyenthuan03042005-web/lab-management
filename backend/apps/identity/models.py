from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class Faculty(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True, default="")
    email = models.EmailField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name = "Khoa"
        verbose_name_plural = "Khoa"

    def __str__(self):
        return self.name


class Role(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    permissions = models.ManyToManyField(
        "identity.Permission",
        through="identity.RolePermission",
        related_name="roles",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Vai trò"
        verbose_name_plural = "Vai trò"

    def __str__(self):
        return self.name


class Permission(models.Model):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True, default="")
    module = models.CharField(max_length=80, blank=True, default="", db_index=True)

    class Meta:
        ordering = ["module", "code"]
        verbose_name = "Quyền hạn LabSpace"
        verbose_name_plural = "Quyền hạn LabSpace"

    def __str__(self):
        return self.code


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="role_permissions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["role_id", "permission_id"]
        verbose_name = "Quyền của vai trò"
        verbose_name_plural = "Quyền của vai trò"
        constraints = [
            models.UniqueConstraint(fields=("role", "permission"), name="identity_rolepermission_unique"),
        ]

    def __str__(self):
        return f"{self.role} - {self.permission}"


class UserProfile(models.Model):
    class UserType(models.TextChoices):
        STUDENT = "STUDENT", "Sinh viên"
        LECTURER = "LECTURER", "Giảng viên"
        STAFF = "STAFF", "Nhân viên"
        ADMIN = "ADMIN", "Quản trị viên"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lab_profile",
    )
    user_code = models.CharField(max_length=30, unique=True, null=True, blank=True)
    full_name = models.CharField(max_length=150, blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, default="")
    user_type = models.CharField(max_length=20, choices=UserType.choices, blank=True, default="")
    faculty = models.ForeignKey(
        Faculty,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_profiles",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name="user_profiles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user_id"]
        verbose_name = "Hồ sơ người dùng"
        verbose_name_plural = "Hồ sơ người dùng"
        indexes = [models.Index(fields=("faculty", "user_type"))]

    def __str__(self):
        return self.full_name or self.user.get_username()


class SystemPolicy(models.Model):
    key = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=150)
    value = models.TextField()
    description = models.CharField(max_length=500, blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    effective_from = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["key"]
        verbose_name = "Quy định hệ thống"
        verbose_name_plural = "Quy định hệ thống"

    def __str__(self):
        return self.name


_SENSITIVE_AUDIT_KEY_PARTS = (
    "password", "passwd", "otp", "accesstoken", "refreshtoken",
    "token", "secret", "authorization", "cookie",
)


def _redact_audit_value(value):
    if isinstance(value, dict):
        safe = {}
        for key, item in value.items():
            normalized_key = "".join(char for char in str(key).lower() if char.isalnum())
            if any(part in normalized_key for part in _SENSITIVE_AUDIT_KEY_PARTS):
                continue
            safe[key] = _redact_audit_value(item)
        return safe
    if isinstance(value, list):
        return [_redact_audit_value(item) for item in value]
    return value


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lab_audit_logs",
    )
    action = models.CharField(max_length=100, db_index=True)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lab_audit_logs",
    )
    object_id = models.CharField(max_length=100, blank=True, default="")
    target = GenericForeignKey("content_type", "object_id")
    before_data = models.JSONField(default=dict, blank=True)
    after_data = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Nhật ký thao tác"
        verbose_name_plural = "Nhật ký thao tác"
        indexes = [models.Index(fields=("content_type", "object_id"))]

    def save(self, *args, **kwargs):
        self.before_data = _redact_audit_value(self.before_data or {})
        self.after_data = _redact_audit_value(self.after_data or {})
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.action} @ {self.created_at:%Y-%m-%d %H:%M}"


class OneTimeCode(models.Model):
    class Purpose(models.TextChoices):
        REGISTER = "REGISTER", "Registration"
        PASSWORD_RESET = "PASSWORD_RESET", "Password reset"
        EMAIL_CHANGE = "EMAIL_CHANGE", "Email change"

    email = models.EmailField(db_index=True)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    code_hash = models.CharField(max_length=64)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=("email", "purpose", "is_used"))]
        verbose_name = "Mã xác thực dùng một lần"
        verbose_name_plural = "Mã xác thực dùng một lần"

    def __str__(self):
        return f"{self.purpose}: {self.email}"
