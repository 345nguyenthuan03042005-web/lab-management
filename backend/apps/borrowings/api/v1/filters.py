
import django_filters

from apps.borrowings.models import Borrowing


class BorrowingFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Borrowing.Status.choices)
    equipment_id = django_filters.NumberFilter(field_name="equipment_id")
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
