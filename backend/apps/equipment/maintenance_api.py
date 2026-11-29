from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from apps.identity.rbac import HasLabPermission

from .maintenance_models import MaintenanceRecord
from .models import Equipment


class MaintenanceSerializer(serializers.ModelSerializer):
    equipment_name = serializers.CharField(source="equipment.name", read_only=True)
    equipment_code = serializers.CharField(source="equipment.code", read_only=True)
    lab_name = serializers.CharField(source="equipment.lab.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = MaintenanceRecord
        fields = ("id", "equipment", "equipment_name", "equipment_code", "lab_name", "kind", "status", "scheduled_for", "next_due_date", "description", "outcome", "created_by", "created_by_name", "completed_by", "completed_at", "created_at")
        read_only_fields = ("status", "outcome", "created_by", "completed_by", "completed_at", "created_at")

    def validate(self, attrs):
        equipment = attrs.get("equipment", getattr(self.instance, "equipment", None))
        scheduled = attrs.get("scheduled_for", getattr(self.instance, "scheduled_for", None))
        due = attrs.get("next_due_date", getattr(self.instance, "next_due_date", None))
        if equipment and equipment.status == Equipment.Status.BORROWED:
            raise serializers.ValidationError({"equipment": "Không thể lên lịch khi thiết bị đang được mượn."})
        if scheduled and due and due < scheduled:
            raise serializers.ValidationError({"next_due_date": "Ngày hiệu chuẩn tiếp theo phải sau ngày thực hiện."})
        if scheduled and scheduled < timezone.localdate():
            raise serializers.ValidationError({"scheduled_for": "Ngày thực hiện không được ở quá khứ."})
        if equipment:
            active = MaintenanceRecord.objects.filter(
                equipment=equipment,
                status__in=[MaintenanceRecord.Status.SCHEDULED, MaintenanceRecord.Status.IN_PROGRESS],
            )
            if self.instance:
                active = active.exclude(pk=self.instance.pk)
            if active.exists():
                raise serializers.ValidationError({"equipment": "Thiết bị đã có lịch chưa hoàn tất."})
        return attrs


class MaintenanceViewSet(viewsets.ModelViewSet):
    serializer_class = MaintenanceSerializer
    permission_classes = (HasLabPermission,)
    queryset = MaintenanceRecord.objects.select_related("equipment", "equipment__lab", "created_by", "completed_by")
    filterset_fields = ("status", "kind", "equipment", "equipment__lab")
    search_fields = ("equipment__code", "equipment__name", "description")
    ordering_fields = ("scheduled_for", "created_at")

    def get_queryset(self):
        if self.action in {"update", "partial_update", "destroy", "start", "complete"}:
            return MaintenanceRecord.objects.select_for_update()
        return super().get_queryset()

    def get_permissions(self):
        permission_by_action = {
            "list": "maintenance.view", "retrieve": "maintenance.view",
            "create": "maintenance.manage", "update": "maintenance.manage",
            "partial_update": "maintenance.manage", "destroy": "maintenance.manage",
            "start": "maintenance.start", "complete": "maintenance.complete",
        }
        self.permission_codes = permission_by_action.get(self.action)
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        record = serializer.instance
        if record.status != MaintenanceRecord.Status.SCHEDULED and (
            "equipment" in serializer.validated_data
            and serializer.validated_data["equipment"].pk != record.equipment_id
        ):
            raise ValidationError({"equipment": "Chỉ được đổi thiết bị khi lịch còn ở trạng thái đã lên lịch."})
        serializer.save()

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        if instance.status == MaintenanceRecord.Status.IN_PROGRESS:
            raise ValidationError("Hãy hoàn tất lịch bảo trì trước khi xóa.")
        instance.delete()

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def start(self, request, pk=None):
        record = self.get_object()
        if record.status != MaintenanceRecord.Status.SCHEDULED:
            raise ValidationError("Chỉ có thể bắt đầu lịch đang ở trạng thái đã lên lịch.")
        equipment = Equipment.objects.select_for_update().get(pk=record.equipment_id)
        if equipment.status == Equipment.Status.BORROWED:
            raise ValidationError("Thiết bị đang được mượn, chưa thể bảo trì.")
        record.status = MaintenanceRecord.Status.IN_PROGRESS
        record.save(update_fields=["status"])
        equipment.status = Equipment.Status.MAINTENANCE
        equipment.save(update_fields=["status"])
        return Response(self.get_serializer(record).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def complete(self, request, pk=None):
        record = self.get_object()
        if record.status != MaintenanceRecord.Status.IN_PROGRESS:
            raise ValidationError("Chỉ có thể hoàn tất lịch đang thực hiện.")
        outcome = serializers.CharField(max_length=500, allow_blank=False).run_validation(request.data.get("outcome", ""))
        due = serializers.DateField(required=False, allow_null=True).run_validation(request.data.get("next_due_date")) if request.data.get("next_due_date") else None
        if due and due < timezone.localdate():
            raise ValidationError({"next_due_date": "Ngày hiệu chuẩn tiếp theo phải ở tương lai."})
        equipment = Equipment.objects.select_for_update().get(pk=record.equipment_id)
        if equipment.status != Equipment.Status.MAINTENANCE:
            raise ValidationError("Trạng thái thiết bị đã thay đổi. Hãy kiểm tra thiết bị trước khi hoàn tất.")
        record.status = MaintenanceRecord.Status.COMPLETED
        record.outcome = outcome
        record.completed_by = request.user
        record.completed_at = timezone.now()
        if due:
            record.next_due_date = due
        record.save(update_fields=["status", "outcome", "completed_by", "completed_at", "next_due_date"])
        equipment.status = Equipment.Status.AVAILABLE
        equipment.save(update_fields=["status"])
        return Response(self.get_serializer(record).data)
