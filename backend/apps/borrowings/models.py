from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Borrowing(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ duyệt"
        APPROVED = "APPROVED", "Đã duyệt"
        REJECTED = "REJECTED", "Từ chối"
        BORROWED = "BORROWED", "Đang mượn"
        PARTIALLY_RETURNED = "PARTIALLY_RETURNED", "Partially returned"
        RETURNED = "RETURNED", "Đã trả"
        OVERDUE = "OVERDUE", "Quá hạn"
        CANCELLED = "CANCELLED", "Đã hủy"

    class ReturnCondition(models.TextChoices):
        GOOD = "GOOD", "Tốt"
        DAMAGED = "DAMAGED", "Hư hỏng"

    code = models.CharField(max_length=20, unique=True)
    borrower = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="borrowings")
    equipment = models.ForeignKey("equipment.Equipment", on_delete=models.PROTECT, related_name="borrowings")
    requested_at = models.DateTimeField(default=timezone.now, editable=False)
    borrow_date = models.DateField()
    due_date = models.DateField()
    returned_at = models.DateField(null=True, blank=True)
    checked_out_at = models.DateTimeField(null=True, blank=True)
    checked_out_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="checked_out_borrowings")
    return_condition = models.CharField(max_length=12, choices=ReturnCondition.choices, blank=True, default="")
    return_notes = models.CharField(max_length=500, blank=True, default="")
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="received_borrowings")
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
        verbose_name = "Borrowing"
        verbose_name_plural = "Borrowings"

    def __str__(self):
        return f"{self.code} - {self.get_status_display()}"

    def clean(self):
        if self.borrow_date and self.due_date and self.due_date < self.borrow_date:
            raise ValidationError({"due_date": "Ngày trả dự kiến không được trước ngày mượn."})


class BorrowingItem(models.Model):
    borrowing = models.ForeignKey(Borrowing, on_delete=models.PROTECT, related_name="items")
    equipment = models.ForeignKey(
        "equipment.Equipment",
        on_delete=models.PROTECT,
        related_name="borrowing_items",
    )
    condition_at_checkout = models.ForeignKey(
        "equipment.EquipmentCondition",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="borrowed_items_at_checkout",
    )
    notes = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Borrowed item"
        verbose_name_plural = "Borrowed items"
        constraints = [
            models.UniqueConstraint(
                fields=("borrowing", "equipment"),
                name="borrowings_item_equipment_unique",
            ),
            models.UniqueConstraint(
                fields=("borrowing", "id"),
                name="bi_borrowing_id_pair_uq",
            ),
        ]
        indexes = [models.Index(fields=("equipment", "borrowing"))]

    def __str__(self):
        return f"{self.borrowing.code} - {self.equipment.code}"


class ReturnReceipt(models.Model):
    borrowing = models.ForeignKey(Borrowing, on_delete=models.PROTECT, related_name="return_receipts")
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_return_receipts",
    )
    received_at = models.DateTimeField(default=timezone.now, db_index=True)
    notes = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at", "-id"]
        verbose_name = "Return receipt"
        verbose_name_plural = "Return receipts"
        indexes = [models.Index(fields=("borrowing", "received_at"))]
        constraints = [
            models.UniqueConstraint(
                fields=("borrowing", "id"),
                name="rr_borrowing_id_pair_uq",
            ),
        ]

    def __str__(self):
        return f"Return for {self.borrowing.code} at {self.received_at:%Y-%m-%d %H:%M}"


class ReturnItem(models.Model):
    borrowing = models.ForeignKey(
        Borrowing,
        on_delete=models.PROTECT,
        related_name="return_items",
        db_constraint=False,
        db_index=False,
    )
    receipt = models.ForeignKey(ReturnReceipt, on_delete=models.PROTECT, related_name="items")
    borrowing_item = models.OneToOneField(
        BorrowingItem,
        on_delete=models.PROTECT,
        related_name="return_item",
    )
    condition = models.ForeignKey(
        "equipment.EquipmentCondition",
        on_delete=models.PROTECT,
        related_name="returned_items",
    )
    notes = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Returned item"
        verbose_name_plural = "Returned items"
        indexes = [
            models.Index(fields=("borrowing", "receipt"), name="ri_borr_receipt_idx"),
            models.Index(fields=("borrowing", "borrowing_item"), name="ri_borr_item_idx"),
        ]

    def clean(self):
        if (
            self.borrowing_id
            and self.receipt_id
            and self.borrowing_item_id
            and (
                self.borrowing_id != self.receipt.borrowing_id
                or self.borrowing_id != self.borrowing_item.borrowing_id
            )
        ):
            raise ValidationError({"borrowing": "The receipt and borrowed item must belong to this borrowing."})
        if (
            self.receipt_id
            and self.borrowing_item_id
            and self.receipt.borrowing_id != self.borrowing_item.borrowing_id
        ):
            raise ValidationError({"borrowing_item": "The borrowed item does not belong to this return receipt's borrowing."})

    def __str__(self):
        return f"{self.borrowing_item.equipment.code} - {self.condition.code}"
