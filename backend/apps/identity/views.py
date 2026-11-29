from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import BasePermission

from .models import OneTimeCode
from .otp import OtpDeliveryUnavailable, consume_code, issue_code
from .serializers import (
    AdminAccountSerializer,
    AssignableRoleSerializer,
    EmailChangeRequestSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileSerializer,
    RegistrationSerializer,
    RegistrationVerifySerializer,
)
from .models import Role, UserProfile
from .rbac import HasLabPermission, get_user_permissions
from .registration import create_verified_member
from .role_assignment import assign_role

User = get_user_model()


class RegistrationView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        first_name, _, last_name = values["full_name"].strip().partition(" ")
        issue_code(values["email"], OneTimeCode.Purpose.REGISTER, {
            "username": values["username"],
            "email": values["email"],
            "first_name": first_name,
            "last_name": last_name,
            "password": make_password(values["password"]),
        })
        return Response({"detail": "Mã xác thực đã được gửi đến email của bạn."}, status=status.HTTP_202_ACCEPTED)


class RegistrationVerifyView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = RegistrationVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        invalid_code = None
        with transaction.atomic():
            lock_email_verification(values["email"])
            try:
                record = consume_code(values["email"], OneTimeCode.Purpose.REGISTER, values["code"])
            except ValidationError as exc:
                invalid_code = exc
            else:
                user = create_verified_member(record)
        if invalid_code is not None:
            raise invalid_code
        return Response({"id": user.pk, "username": user.get_username()}, status=status.HTTP_201_CREATED)


class CurrentUserView(APIView):
    permission_classes = (IsAuthenticated, HasLabPermission)

    def get_permissions(self):
        self.permission_codes = "profile.view_own" if self.request.method == "GET" else "profile.update_own"
        return super().get_permissions()

    def get(self, request):
        return Response(self._serialize_user(request.user))

    def patch(self, request):
        serializer = ProfileSerializer(instance=request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(self._serialize_user(serializer.save()))

    @staticmethod
    def _serialize_user(user):
        permissions = sorted(get_user_permissions(user))
        profile = UserProfile.objects.select_related("role").filter(user_id=user.pk, role__is_active=True).first()
        return {
            "id": user.pk,
            "username": user.get_username(),
            "full_name": user.get_full_name() or user.get_username(),
            "email": user.email,
            "is_staff": user.is_staff or user.is_superuser,
            "is_superuser": user.is_superuser,
            "profile": ({"full_name": profile.full_name, "user_code": profile.user_code, "user_type": profile.user_type} if profile else None),
            "permissions": permissions,
        }


def lock_email_verification(email):
    # Registration and email changes can both claim an address. Lock the oldest
    # code for the address so concurrent confirmations check account ownership in order.
    OneTimeCode.objects.select_for_update().filter(email=email.strip().lower()).order_by("pk").first()


class EmailChangeView(APIView):
    permission_classes = (IsAuthenticated, HasLabPermission)
    permission_codes = "profile.update_own"

    def post(self, request):
        serializer = EmailChangeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        email = values["email"].lower()
        if not request.user.check_password(values["password"]):
            raise ValidationError({"password": "Mật khẩu hiện tại không đúng."})
        self.validate_new_address(request.user, email)
        issue_code(email, OneTimeCode.Purpose.EMAIL_CHANGE, self.payload(request.user))
        return Response({"detail": "Mã xác nhận đã được gửi đến email mới."}, status=status.HTTP_202_ACCEPTED)

    @staticmethod
    def payload(user):
        return {"user_id": user.pk, "previous_email": user.email.lower()}

    @staticmethod
    def validate_new_address(user, email):
        if email == user.email.lower():
            raise ValidationError({"email": "Hãy nhập email khác địa chỉ hiện tại."})
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError({"email": "Email này đã được sử dụng."})


class EmailChangeConfirmView(APIView):
    permission_classes = EmailChangeView.permission_classes
    permission_codes = EmailChangeView.permission_codes

    def post(self, request):
        serializer = RegistrationVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        email = values["email"].lower()
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            lock_email_verification(email)
            EmailChangeView.validate_new_address(user, email)
            try:
                consume_code(email, OneTimeCode.Purpose.EMAIL_CHANGE, values["code"], expected_payload=EmailChangeView.payload(user))
            except ValidationError as exc:
                return Response(exc.detail, status=status.HTTP_400_BAD_REQUEST)
            OneTimeCode.objects.filter(
                email__in=(user.email.lower(), email),
                purpose=OneTimeCode.Purpose.PASSWORD_RESET,
                is_used=False,
            ).update(is_used=True)
            user.email = email
            user.save(update_fields=["email"])
        return Response(CurrentUserView._serialize_user(user))


class RoleAssignmentPermission(BasePermission):
    """Admin APIs require the dedicated permission; superuser uses audited break-glass."""
    def has_permission(self, request, view):
        view.permission_codes = "identity.users.assign_role"
        return HasLabPermission().has_permission(request, view)


class UserReadPermission(BasePermission):
    def has_permission(self, request, view):
        view.permission_codes = "identity.users.view"
        return HasLabPermission().has_permission(request, view)


class AdminUserListView(ListAPIView):
    permission_classes = (IsAuthenticated, UserReadPermission)
    serializer_class = AdminAccountSerializer
    queryset = User.objects.select_related("lab_profile__role").order_by("pk")
    search_fields = ("username", "email", "first_name", "last_name", "lab_profile__full_name")
    filterset_fields = ("is_active",)

    def list(self, request, *args, **kwargs):
        if "page" in request.query_params:
            return super().list(request, *args, **kwargs)
        users = self.filter_queryset(self.get_queryset())[:500]
        return Response({"results": self.get_serializer(users, many=True).data})


class AdminUserDetailView(RetrieveAPIView):
    permission_classes = (IsAuthenticated, UserReadPermission)
    serializer_class = AdminAccountSerializer
    queryset = User.objects.select_related("lab_profile__role")
    lookup_url_kwarg = "user_id"


class RoleListView(APIView):
    permission_classes = (IsAuthenticated, RoleAssignmentPermission)

    def get(self, request):
        roles = Role.objects.filter(is_active=True).prefetch_related("permissions").order_by("name")
        return Response({"results": AssignableRoleSerializer(roles, many=True).data})


class AssignRoleView(APIView):
    permission_classes = (IsAuthenticated, RoleAssignmentPermission)

    def post(self, request, user_id):
        role_id = request.data.get("role_id")
        if isinstance(role_id, bool) or not str(role_id or "").isdigit():
            raise ValidationError({"role_id": "Cần cung cấp vai trò đang hoạt động hợp lệ."})
        target, profile = assign_role(
            actor=request.user,
            target_id=user_id,
            role_id=int(role_id),
            remote_addr=request.META.get("REMOTE_ADDR"),
        )
        return Response({"user_id": target.pk, "role_id": profile.role_id, "is_active": target.is_active})


class PasswordResetRequestView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).order_by("pk").first()
        if user:
            try:
                issue_code(email, OneTimeCode.Purpose.PASSWORD_RESET, {"user_id": user.pk})
            except (ValidationError, OtpDeliveryUnavailable):
                pass
        return Response({"detail": "Nếu email tồn tại, mã đặt lại mật khẩu đã được gửi."})


class PasswordResetConfirmView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        invalid_code = {"detail": "Mã không đúng hoặc đã hết hạn."}
        with transaction.atomic():
            user = User.objects.select_for_update().filter(email__iexact=email, is_active=True).order_by("pk").first()
            if not user:
                return Response(invalid_code, status=status.HTTP_400_BAD_REQUEST)
            try:
                consume_code(
                    email, OneTimeCode.Purpose.PASSWORD_RESET, serializer.validated_data["code"],
                    expected_payload={"user_id": user.pk},
                )
            except ValidationError:
                return Response(invalid_code, status=status.HTTP_400_BAD_REQUEST)
            user.set_password(serializer.validated_data["new_password"])
            user.save(update_fields=["password"])
        return Response({"detail": "Mật khẩu đã được cập nhật. Bạn có thể đăng nhập."})
