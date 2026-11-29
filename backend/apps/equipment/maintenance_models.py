from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class MaintenanceRecord(models.Model):
    class Kind(models.TextChoices):
        MAINTENANCE = "MAINTENANCE", "Bảo trì"
        CALIBRATION = "CALIBRATION", "Hiệu chuẩn"

    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Đã lên lịch"
        IN_PROGRESS = "IN_PROGRESS", "Đang thực hiện"
        COMPLETED = "COMPLETED", "Hoàn thành"
        CANCELLED = "CANCELLED", "Đã hủy"

    equipment = models.ForeignKey("equipment.Equipment", on_delete=models.PROTECT, related_name="maintenance_records")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED, db_index=True)
    scheduled_for = models.DateField(db_index=True)
    next_due_date = models.DateField(null=True, blank=True)
    description = models.CharField(max_length=500)
    outcome = models.CharField(max_length=500, blank=True, default="")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_maintenance_records")
    completed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="completed_maintenance_records")
    completed_at = models.DateTimeField(null=True, blank=True)
    cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    provider_name = models.CharField(max_length=150, blank=True, default="")
    attachment = models.FileField(upload_to="maintenance/", null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-scheduled_for", "-created_at"]
        indexes = [models.Index(fields=["equipment", "status"])]
        verbose_name = "Lịch sử bảo trì/hiệu chuẩn"
        verbose_name_plural = "Lịch sử bảo trì/hiệu chuẩn"
        constraints = [
            models.CheckConstraint(
                condition=Q(cost__isnull=True) | Q(cost__gte=0),
                name="maintenance_cost_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.equipment.code} - {self.get_kind_display()}"
