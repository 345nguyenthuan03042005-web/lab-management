
from datetime import date

from django.test import SimpleTestCase

from apps.borrowings.domain.exceptions import (
    InvalidBorrowingDateError,
    InvalidBorrowingStateError,
)
from apps.borrowings.domain.policies import (
    validate_borrowing_dates,
    ensure_can_approve,
    ensure_can_cancel,
    ensure_can_view,
)


class BorrowingPolicyTests(SimpleTestCase):
    def test_valid_dates(self):
        validate_borrowing_dates(
            date(2026, 10, 10),
            date(2026, 10, 12),
        )

    def test_due_date_before_borrow_date(self):
        with self.assertRaises(InvalidBorrowingDateError):
            validate_borrowing_dates(
                date(2026, 10, 12),
                date(2026, 10, 10),
            )

    def test_pending_can_be_approved(self):
        ensure_can_approve("PENDING")

    def test_returned_borrowing_cannot_be_approved(self):
        with self.assertRaises(InvalidBorrowingStateError):
            ensure_can_approve("RETURNED")

    def test_pending_can_be_cancelled(self):
        ensure_can_cancel("PENDING")

    def test_borrowed_cannot_be_cancelled(self):
        with self.assertRaises(InvalidBorrowingStateError):
            ensure_can_cancel("BORROWED")

    def test_owner_can_view(self):
        ensure_can_view(
            borrower_id=10,
            current_user_id=10,
            is_staff=False,
        )

    def test_other_user_cannot_view(self):
        from apps.borrowings.domain.exceptions import PermissionDeniedError

        with self.assertRaises(PermissionDeniedError):
            ensure_can_view(
                borrower_id=10,
                current_user_id=20,
                is_staff=False,
            )

    def test_staff_can_view_other_users_borrowing(self):
        ensure_can_view(
            borrower_id=10,
            current_user_id=20,
            is_staff=True,
        )
