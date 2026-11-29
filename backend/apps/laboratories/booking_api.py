from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.identity.rbac import HasLabPermission, has_lab_permission

from .booking_models import LabBooking
from .models import Lab


class LabBookingSerializer(serializers.ModelSerializer):
    lab_name = serializers.CharField(source="lab.name", read_only=True)
    requester_name = serializers.SerializerMethodField()

    class Meta:
        model = LabBooking
        fields = ("id", "lab", "lab_name", "requester", "requester_name", "title", "purpose", "start_at", "end_at", "attendees", "status", "reviewed_by", "reviewed_at", "review_note", "created_at")
        read_only_fields = ("requester", "status", "reviewed_by", "reviewed_at", "review_note", "created_at")

    def get_requester_name(self, obj) -> str:
        requester = obj.requester
        return requester.get_full_name().strip() or requester.get_username()

    def validate(self, attrs):
        lab = attrs.get("lab", getattr(self.instance, "lab", None))
        start = attrs.get("start_at", getattr(self.instance, "start_at", None))
        end = attrs.get("end_at", getattr(self.instance, "end_at", None))
        attendees = attrs.get("attendees", getattr(self.instance, "attendees", 1))
        if start and end:
            if start <= timezone.now():
                raise serializers.ValidationError({"start_at": "Thời gian bắt đầu phải ở tương lai."})
            if end <= start:
                raise serializers.ValidationError({"end_at": "Thời gian kết thúc phải sau thời gian bắt đầu."})
        if lab and attendees > lab.capacity:
            raise serializers.ValidationError({"attendees": f"Số người vượt sức chứa phòng ({lab.capacity})."})
        if lab and start and end:
            conflicts = LabBooking.objects.filter(lab=lab, status__in=[LabBooking.Status.PENDING, LabBooking.Status.APPROVED], start_at__lt=end, end_at__gt=start)
            if self.instance:
                conflicts = conflicts.exclude(pk=self.instance.pk)
            if conflicts.exists():
                raise serializers.ValidationError({"start_at": "Phòng đã có lịch chờ duyệt hoặc được duyệt trong khung giờ này."})
        return attrs


class LabBookingViewSet(viewsets.ModelViewSet):
    serializer_class = LabBookingSerializer
    permission_classes = (HasLabPermission,)
    queryset = LabBooking.objects.select_related("lab", "requester", "reviewed_by")
    filterset_fields = ("status", "lab")
    search_fields = ("title", "purpose", "lab__name")
    ordering_fields = ("start_at", "created_at")
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action in {"update", "partial_update", "destroy", "approve", "reject"}:
            qs = qs.select_related(None).select_for_update()
        return qs if has_lab_permission(self.request.user, "lab_bookings.view_all") else qs.filter(requester=self.request.user)

    def get_permissions(self):
        permission_by_action = {
            "list": ("lab_bookings.view_own", "lab_bookings.view_all"),
            "retrieve": ("lab_bookings.view_own", "lab_bookings.view_all"),
            "create": "lab_bookings.create",
            "update": "lab_bookings.update_own", "partial_update": "lab_bookings.update_own",
            "destroy": ("lab_bookings.cancel_own", "lab_bookings.cancel_any"),
            "approve": "lab_bookings.review", "reject": "lab_bookings.review",
        }
        self.permission_codes = permission_by_action.get(self.action)
        return super().get_permissions()

    @staticmethod
    def _lock_bookable_lab(lab_id):
        lab = Lab.objects.select_for_update().get(pk=lab_id)
        if lab.status in Lab.BOOKING_BLOCKED_STATUSES:
            raise ValidationError({"lab": "Phòng đang tạm ngưng hoặc bảo trì, không thể đặt lịch."})
        return lab

    def perform_create(self, serializer):
        with transaction.atomic():
            lab = serializer.validated_data["lab"]
            lab_id = lab.pk
            self._lock_bookable_lab(lab_id)
            start = serializer.validated_data["start_at"]
            end = serializer.validated_data["end_at"]
            conflict = LabBooking.objects.filter(
                lab_id=lab_id,
                status__in=[LabBooking.Status.PENDING, LabBooking.Status.APPROVED],
                start_at__lt=end,
                end_at__gt=start,
            ).exists()
            if conflict:
                raise ValidationError({"start_at": "Phòng vừa được đăng ký trong khung giờ này. Hãy tải lại lịch."})
            serializer.save(requester=self.request.user)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        booking = serializer.instance
        if booking.status != LabBooking.Status.PENDING:
            raise ValidationError("Chỉ lịch còn chờ duyệt mới được sửa.")
        if booking.requester_id != self.request.user.id:
            raise ValidationError("Chỉ chủ phiếu mới được sửa đăng ký.")
        lab_id = serializer.validated_data.get("lab", booking.lab).pk
        self._lock_bookable_lab(lab_id)
        start = serializer.validated_data.get("start_at", booking.start_at)
        end = serializer.validated_data.get("end_at", booking.end_at)
        conflict = LabBooking.objects.filter(
            lab_id=lab_id,
            status__in=[LabBooking.Status.PENDING, LabBooking.Status.APPROVED],
            start_at__lt=end,
            end_at__gt=start,
        ).exclude(pk=booking.pk).exists()
        if conflict:
            raise ValidationError({"start_at": "Phòng vừa được đăng ký trong khung giờ này. Hãy tải lại lịch."})
        serializer.save()

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        if not has_lab_permission(self.request.user, "lab_bookings.cancel_any") and (instance.requester_id != self.request.user.id or instance.status != LabBooking.Status.PENDING):
            raise ValidationError("Chỉ chủ phiếu được hủy khi lịch còn chờ duyệt.")
        if instance.status == LabBooking.Status.APPROVED:
            if not has_lab_permission(self.request.user, "lab_bookings.cancel_any"):
                raise ValidationError("Lịch đã duyệt cần quản lý hủy.")
            if instance.start_at <= timezone.now():
                raise ValidationError("Không thể hủy lịch đã bắt đầu hoặc đã qua.")
        instance.status = LabBooking.Status.CANCELLED
        instance.save(update_fields=["status"])

    @transaction.atomic
    def _review(self, request, status_value):
        booking = self.get_object()
        if booking.status != LabBooking.Status.PENDING:
            raise ValidationError("Chỉ phiếu chờ duyệt mới được xử lý.")
        if status_value == LabBooking.Status.APPROVED:
            if booking.start_at <= timezone.now():
                raise ValidationError("Không thể duyệt lịch đã qua thời gian bắt đầu.")
            self._lock_bookable_lab(booking.lab_id)
            conflict = LabBooking.objects.filter(lab_id=booking.lab_id, status=LabBooking.Status.APPROVED, start_at__lt=booking.end_at, end_at__gt=booking.start_at).exclude(pk=booking.pk).exists()
            if conflict:
                raise ValidationError("Khung giờ vừa được duyệt cho một phiếu khác.")
        note = serializers.CharField(max_length=500, allow_blank=True).run_validation(request.data.get("note", ""))
        booking.status = status_value
        booking.reviewed_by = request.user
        booking.reviewed_at = timezone.now()
        booking.review_note = note
        booking.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note"])
        return Response(self.get_serializer(booking).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._review(request, LabBooking.Status.APPROVED)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._review(request, LabBooking.Status.REJECTED)
