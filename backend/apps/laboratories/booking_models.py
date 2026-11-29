from django.conf import settings
from django.db import models
from django.utils import timezone


class LabBooking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ duyệt"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Từ chối"
        CANCELLED = "CANCELLED", "Đã hủy"

    lab = models.ForeignKey("laboratories.Lab", on_delete=models.PROTECT, related_name="bookings")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lab_bookings")
    title = models.CharField(max_length=180)
    purpose = models.CharField(max_length=500)
    start_at = models.DateTimeField(db_index=True)
    end_at = models.DateTimeField(db_index=True)
    attendees = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_lab_bookings")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["start_at"]
        indexes = [models.Index(fields=["lab", "status", "start_at", "end_at"])]
        verbose_name = "Đăng ký phòng Lab"
        verbose_name_plural = "Đăng ký phòng Lab"

    def __str__(self):
        return f"{self.lab.code} - {self.title}"
