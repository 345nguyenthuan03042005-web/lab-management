
from django.contrib.auth import get_user_model
from django.db.models import Prefetch, QuerySet
from django.utils import timezone

from apps.borrowings.models import Borrowing, BorrowingItem, ReturnItem, ReturnReceipt
from apps.equipment.models import Equipment
from apps.identity.rbac import has_lab_permission

User = get_user_model()


class BorrowingRepository:
    @staticmethod
    def mark_overdue() -> None:
        now = timezone.now()
        Borrowing.objects.filter(
            status=Borrowing.Status.BORROWED,
            due_date__lt=timezone.localdate(now),
        ).update(status=Borrowing.Status.OVERDUE, updated_at=now)

    @staticmethod
    def get_queryset() -> QuerySet:
        return Borrowing.objects.select_related("borrower__lab_profile", "equipment", "approved_by").prefetch_related(
            Prefetch(
                "items",
                queryset=BorrowingItem.objects.select_related("equipment", "condition_at_checkout").prefetch_related(
                    Prefetch("return_item", queryset=ReturnItem.objects.select_related("condition"))
                ),
            ),
            Prefetch(
                "return_receipts",
                queryset=ReturnReceipt.objects.select_related("received_by").prefetch_related(
                    Prefetch(
                        "items",
                        queryset=ReturnItem.objects.select_related("condition", "borrowing_item__equipment"),
                    )
                ),
            ),
        )

    @classmethod
    def get_by_id(cls, borrowing_id: int) -> Borrowing | None:
        return cls.get_queryset().filter(pk=borrowing_id).first()

    @classmethod
    def get_by_id_for_update(cls, borrowing_id: int) -> Borrowing | None:
        return (
            Borrowing.objects.select_for_update()
            .filter(pk=borrowing_id)
            .first()
        )

    @staticmethod
    def get_items_for_update(borrowing: Borrowing) -> list[BorrowingItem]:
        items = list(
            BorrowingItem.objects.select_for_update()
            .filter(borrowing_id=borrowing.pk)
            .order_by("equipment_id", "pk")
        )
        if not items:
            # Compatibility for a legacy row that has not yet acquired its child row.
            item, _ = BorrowingItem.objects.get_or_create(
                borrowing_id=borrowing.pk,
                equipment_id=borrowing.equipment_id,
                defaults={"notes": borrowing.notes or ""},
            )
            items = [item]
        return items

    @staticmethod
    def get_equipments_for_update(equipment_ids: list[int]):
        return list(
            Equipment.objects.select_for_update()
            .filter(pk__in=equipment_ids)
            .order_by("pk")
        )

    @staticmethod
    def get_user_by_id(user_id: int):
        return User.objects.filter(pk=user_id).first()

    @staticmethod
    def has_active_borrowing(equipment_id: int, exclude_borrowing_id: int | None = None) -> bool:
        active_statuses = [
            Borrowing.Status.PENDING,
            Borrowing.Status.APPROVED,
            Borrowing.Status.BORROWED,
            Borrowing.Status.PARTIALLY_RETURNED,
            Borrowing.Status.OVERDUE,
        ]
        item_borrowings = BorrowingItem.objects.filter(
            equipment_id=equipment_id,
            borrowing__status__in=active_statuses,
            return_item__isnull=True,
        ).select_for_update()
        legacy_borrowings = Borrowing.objects.filter(
            equipment_id=equipment_id,
            status__in=active_statuses,
            items__isnull=True,
        ).select_for_update()
        if exclude_borrowing_id is not None:
            item_borrowings = item_borrowings.exclude(borrowing_id=exclude_borrowing_id)
            legacy_borrowings = legacy_borrowings.exclude(pk=exclude_borrowing_id)
        return item_borrowings.exists() or legacy_borrowings.exists()

    @staticmethod
    def create(**validated_data) -> Borrowing:
        return Borrowing.objects.create(**validated_data)

    @staticmethod
    def save(borrowing: Borrowing, update_fields=None) -> Borrowing:
        borrowing.save(update_fields=update_fields)
        return borrowing

    @classmethod
    def list_for_user(cls, user) -> QuerySet:
        queryset = cls.get_queryset()
        if has_lab_permission(user, "borrowings.view_all"):
            return queryset
        return queryset.filter(borrower=user)
