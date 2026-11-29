from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Permission, Role

User = get_user_model()


class AdminAccountSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "full_name", "email", "is_active", "is_staff", "is_superuser", "date_joined", "profile")

    def get_full_name(self, user):
        profile = getattr(user, "lab_profile", None)
        return user.get_full_name() or (profile.full_name if profile else "") or user.get_username()

    def get_profile(self, user):
        profile = getattr(user, "lab_profile", None)
        if profile is None:
            return None
        return {
            "role_id": profile.role_id,
            "role_name": profile.role.name,
            "full_name": profile.full_name,
        }


class RolePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ("code", "name", "module")


class AssignableRoleSerializer(serializers.ModelSerializer):
    permissions = RolePermissionSerializer(many=True, read_only=True)

    class Meta:
        model = Role
        fields = ("id", "name", "permissions")


class LabTokenObtainPairSerializer(TokenObtainPairSerializer):
    default_error_messages = {
        "no_active_account": "Tên đăng nhập hoặc mật khẩu không đúng, hoặc tài khoản chưa được kích hoạt.",
    }


class RegistrationSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Tên đăng nhập này đã được sử dụng.")
        return value

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email này đã được sử dụng.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value


class RegistrationVerifySerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.RegexField(r"^\d{6}$")


class EmailChangeRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class ProfileSerializer(serializers.Serializer):
    username = serializers.CharField(read_only=True)
    full_name = serializers.CharField(max_length=150, required=False)
    email = serializers.EmailField()

    def validate_email(self, value):
        value = value.strip().lower()
        if value != self.instance.email.lower():
            raise serializers.ValidationError("Hãy dùng chức năng đổi email để xác thực địa chỉ mới.")
        return value

    def update(self, instance, validated_data):
        update_fields = []
        if "full_name" in validated_data:
            first_name, _, last_name = validated_data["full_name"].strip().partition(" ")
            instance.first_name = first_name
            instance.last_name = last_name
            update_fields.extend(["first_name", "last_name"])
        if update_fields:
            instance.save(update_fields=update_fields)
        return instance


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.RegexField(r"^\d{6}$")
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value
