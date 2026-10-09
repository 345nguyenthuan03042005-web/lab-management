
from django.contrib.auth import get_user_model
from django.db.models import QuerySet

from apps.borrowings.models import Borrowing

User = get_user_model()


class BorrowingRepository:
    @staticmethod
    def get_queryset() -> QuerySet:
        return Borrowing.objects.select_related(
            "borrower",
            "equipment",
            "approved_by",
        )

    @classmethod
    def get_by_id(cls, borrowing_id: int) -> Borrowing | None:
        return cls.get_queryset().filter(pk=borrowing_id).first()

    @classmethod
    def get_by_id_for_update(cls, borrowing_id: int) -> Borrowing | None:
        return (
            Borrowing.objects.select_for_update()
            .select_related("borrower", "equipment", "approved_by")
            .filter(pk=borrowing_id)
            .first()
        )

    @staticmethod
    def get_user_by_id(user_id: int):
        return User.objects.filter(pk=user_id).first()

    @staticmethod
    def has_active_borrowing(equipment_id: int) -> bool:
        active_statuses = [
            Borrowing.Status.PENDING,
            Borrowing.Status.APPROVED,
            Borrowing.Status.BORROWED,
            Borrowing.Status.OVERDUE,
        ]
        return Borrowing.objects.filter(
            equipment_id=equipment_id,
            status__in=active_statuses,
        ).exists()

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
        if user.is_staff or user.is_superuser:
            return queryset
        return queryset.filter(borrower=user)
