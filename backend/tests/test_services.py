
from datetime import date

from django.test import SimpleTestCase

from apps.borrowings.domain.exceptions import (
    EquipmentUnavailableError,
    InvalidBorrowingDateError,
)
from apps.borrowings.domain.services import (
    validate_new_borrowing,
    is_active_status,
)


class BorrowingServiceTests(SimpleTestCase):
    def test_available_equipment_can_be_requested(self):
        validate_new_borrowing(
            borrow_date=date(2026, 10, 10),
            due_date=date(2026, 10, 12),
            equipment_status="AVAILABLE",
            has_active_borrowing=False,
        )

    def test_unavailable_equipment_is_rejected(self):
        with self.assertRaises(EquipmentUnavailableError):
            validate_new_borrowing(
                borrow_date=date(2026, 10, 10),
                due_date=date(2026, 10, 12),
                equipment_status="BROKEN",
                has_active_borrowing=False,
            )

    def test_equipment_with_active_borrowing_is_rejected(self):
        with self.assertRaises(EquipmentUnavailableError):
            validate_new_borrowing(
                borrow_date=date(2026, 10, 10),
                due_date=date(2026, 10, 12),
                equipment_status="AVAILABLE",
                has_active_borrowing=True,
            )

    def test_invalid_dates_are_rejected(self):
        with self.assertRaises(InvalidBorrowingDateError):
            validate_new_borrowing(
                borrow_date=date(2026, 10, 15),
                due_date=date(2026, 10, 12),
                equipment_status="AVAILABLE",
                has_active_borrowing=False,
            )

    def test_active_statuses(self):
        self.assertTrue(is_active_status("PENDING"))
        self.assertTrue(is_active_status("APPROVED"))
        self.assertTrue(is_active_status("BORROWED"))
        self.assertTrue(is_active_status("OVERDUE"))
        self.assertFalse(is_active_status("RETURNED"))
        self.assertFalse(is_active_status("CANCELLED"))
