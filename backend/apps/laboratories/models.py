from django.conf import settings
from django.db import models


class Lab(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Đang hoạt động"
        INACTIVE = "INACTIVE", "Tạm ngưng"
        MAINTENANCE = "MAINTENANCE", "Đang bảo trì"

    BOOKING_BLOCKED_STATUSES = (Status.INACTIVE, Status.MAINTENANCE)

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    capacity = models.PositiveIntegerField(default=1)
    location = models.CharField(max_length=255, blank=True, default="")
    description = models.CharField(max_length=500, blank=True, default="")
    # Nullable during the additive rollout so existing rooms keep an unknown state
    # until their legacy status values are safely backfilled.
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=None,
        null=True,
        blank=True,
        db_index=True,
    )
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_labs",
    )
    contact_phone = models.CharField(max_length=20, blank=True, default="")
    contact_email = models.EmailField(blank=True, default="")

    class Meta:
        ordering = ["name"]
        verbose_name = "Phòng Lab"
        verbose_name_plural = "Phòng Lab"
        indexes = [models.Index(fields=("status", "name"))]

    def __str__(self):
        return self.name


from .booking_models import LabBooking  # noqa: E402,F401
