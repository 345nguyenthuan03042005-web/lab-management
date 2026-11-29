
import django_filters
from django.db.models import Q
from django.utils import timezone

from apps.borrowings.models import Borrowing


def overdue_borrowings(today):
    return Q(status=Borrowing.Status.OVERDUE) | Q(
        status__in=(Borrowing.Status.BORROWED, Borrowing.Status.PARTIALLY_RETURNED),
        due_date__lt=today,
    )


class BorrowingFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(
        choices=Borrowing.Status.choices,
        method="filter_status",
    )
    equipment_id = django_filters.NumberFilter(method="filter_equipment")
    borrower_id = django_filters.NumberFilter(field_name="borrower_id")
    borrow_date_from = django_filters.DateFilter(
        field_name="borrow_date",
        lookup_expr="gte",
    )
    borrow_date_to = django_filters.DateFilter(
        field_name="borrow_date",
        lookup_expr="lte",
    )
    due_date_from = django_filters.DateFilter(
        field_name="due_date",
        lookup_expr="gte",
    )
    due_date_to = django_filters.DateFilter(
        field_name="due_date",
        lookup_expr="lte",
    )

    class Meta:
        model = Borrowing
        fields = [
            "status",
            "equipment_id",
            "borrower_id",
            "borrow_date_from",
            "borrow_date_to",
            "due_date_from",
            "due_date_to",
        ]

    def filter_equipment(self, queryset, name, value):
        return queryset.filter(Q(equipment_id=value) | Q(items__equipment_id=value)).distinct()

    def filter_status(self, queryset, name, value):
        if value == Borrowing.Status.OVERDUE:
            return queryset.filter(overdue_borrowings(timezone.localdate()))
        if value == Borrowing.Status.BORROWED:
            return queryset.filter(
                status=Borrowing.Status.BORROWED,
                due_date__gte=timezone.localdate(),
            )
        return queryset.filter(status=value)
