from django.conf import settings
from django.db import models
from django.utils import timezone


class Borrowing(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ duyệt"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Từ chối"
        BORROWED = "BORROWED", "Đang mượn"
        RETURNED = "RETURNED", "Đã trả"
        OVERDUE = "OVERDUE", "Quá hạn"
        CANCELLED = "CANCELLED", "Đã hủy"

    code = models.CharField(max_length=20, unique=True)
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="borrowings")
    equipment = models.ForeignKey("equipment.Equipment", on_delete=models.PROTECT, related_name="borrowings")
    requested_at = models.DateTimeField(default=timezone.now, editable=False)
    borrow_date = models.DateField()
    due_date = models.DateField()
    returned_at = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    purpose = models.CharField(max_length=255)
    notes = models.CharField(max_length=255, blank=True, default="")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_borrowings")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-requested_at"]
        indexes = [
            models.Index(fields=["borrower", "status"]),
            models.Index(fields=["equipment", "status"]),
            models.Index(fields=["due_date", "status"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.get_status_display()}"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.borrow_date and self.due_date and self.due_date < self.borrow_date:
            raise ValidationError({"due_date": "Ngày trả dự kiến không được trước ngày mượn."})
