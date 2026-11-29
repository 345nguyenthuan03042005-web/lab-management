from django.db import models
from django.db.models import Q
from django.conf import settings


class EquipmentCategory(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name = "Loại thiết bị"
        verbose_name_plural = "Loại thiết bị"

    def __str__(self):
        return self.name


class Supplier(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    address = models.CharField(max_length=255, blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, default="")
    email = models.EmailField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name = "Nhà cung cấp"
        verbose_name_plural = "Nhà cung cấp"

    def __str__(self):
        return self.name


class EquipmentCondition(models.Model):
    class Code(models.TextChoices):
        GOOD = "GOOD", "Tốt"
        DAMAGED = "DAMAGED", "Hư hỏng"
        LOST = "LOST", "Mất"
        NEEDS_INSPECTION = "NEEDS_INSPECTION", "Cần kiểm tra"

    code = models.CharField(max_length=24, choices=Code.choices, unique=True)
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["code"]
        verbose_name = "Tình trạng vật lý thiết bị"
        verbose_name_plural = "Tình trạng vật lý thiết bị"

    def __str__(self):
        return self.name


class EquipmentLocation(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name = "Vị trí thiết bị"
        verbose_name_plural = "Vị trí thiết bị"

    def __str__(self):
        return self.name


class Equipment(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Sẵn sàng"
        BORROWED = "BORROWED", "Đang được mượn"
        MAINTENANCE = "MAINTENANCE", "Đang bảo trì"
        BROKEN = "BROKEN", "Hỏng"
        RETIRED = "RETIRED", "Retired"
        UNAVAILABLE = "UNAVAILABLE", "Unavailable"

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(EquipmentCategory, on_delete=models.PROTECT, related_name="equipment")
    lab = models.ForeignKey("laboratories.Lab", on_delete=models.PROTECT, related_name="equipment")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name="equipment")
    physical_condition = models.ForeignKey(
        EquipmentCondition,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipment",
    )
    storage_location = models.ForeignKey(
        EquipmentLocation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipment",
    )
    serial_number = models.CharField(max_length=100, blank=True, default="", db_index=True)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    warranty_until = models.DateField(null=True, blank=True)
    description = models.CharField(max_length=1000, blank=True, default="")

    class Meta:
        ordering = ["code"]
        verbose_name = "Thiết bị"
        verbose_name_plural = "Thiết bị"
        indexes = [
            models.Index(fields=("category", "status")),
            models.Index(fields=("lab", "status")),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(purchase_price__isnull=True) | Q(purchase_price__gte=0),
                name="equipment_purchase_price_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"


class IncidentReport(models.Model):
    class Severity(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        CRITICAL = "CRITICAL", "Critical"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        RESOLVED = "RESOLVED", "Resolved"
        CLOSED = "CLOSED", "Closed"

    equipment = models.ForeignKey(Equipment, on_delete=models.PROTECT, related_name="incident_reports")
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_equipment_incidents",
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_equipment_incidents",
    )
    maintenance_record = models.ForeignKey(
        "equipment.MaintenanceRecord",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incident_reports",
    )
    title = models.CharField(max_length=180)
    description = models.TextField()
    severity = models.CharField(max_length=12, choices=Severity.choices, default=Severity.MEDIUM, db_index=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True)
    resolution = models.TextField(blank=True, default="")
    cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    reported_at = models.DateTimeField(auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-reported_at"]
        verbose_name = "Biên bản sự cố"
        verbose_name_plural = "Biên bản sự cố"
        indexes = [models.Index(fields=("equipment", "status", "reported_at"))]
        constraints = [
            models.CheckConstraint(
                condition=Q(cost__isnull=True) | Q(cost__gte=0),
                name="incident_cost_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.equipment.code} - {self.title}"


from .maintenance_models import MaintenanceRecord  # noqa: E402,F401
