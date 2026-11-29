from django.db import transaction
from django.utils import timezone

from apps.borrowings.domain.exceptions import BorrowingNotFoundError, InvalidBorrowingStateError
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment


@transaction.atomic
def execute(borrowing_id: int, staff_id: int) -> Borrowing:
    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)
    if borrowing is None:
        raise BorrowingNotFoundError("Borrowing was not found.")
    if borrowing.status != Borrowing.Status.APPROVED:
        raise InvalidBorrowingStateError("Only approved borrowings can be checked out.")

    today = timezone.localdate()
    if not borrowing.borrow_date <= today <= borrowing.due_date:
        raise InvalidBorrowingStateError("Chỉ được bàn giao từ ngày mượn đến hết hạn trả ghi trên phiếu.")

    items = repository.get_items_for_update(borrowing)
    equipment_ids = sorted({item.equipment_id for item in items})
    equipment_rows = repository.get_equipments_for_update(equipment_ids)
    equipment_by_id = {equipment.pk: equipment for equipment in equipment_rows}
    if len(equipment_by_id) != len(equipment_ids):
        raise BorrowingNotFoundError("One or more equipment records were not found.")
    if any(equipment_by_id[pk].status != Equipment.Status.AVAILABLE for pk in equipment_ids):
        raise InvalidBorrowingStateError("Every equipment item must remain available at checkout.")

    staff = repository.get_user_by_id(staff_id)
    if staff is None:
        raise BorrowingNotFoundError("Staff account was not found.")

    for item in items:
        equipment = equipment_by_id[item.equipment_id]
        item.condition_at_checkout_id = equipment.physical_condition_id
        item.save(update_fields=["condition_at_checkout"])
        equipment.status = Equipment.Status.BORROWED
        equipment.save(update_fields=["status"])

    borrowing.status = Borrowing.Status.BORROWED
    borrowing.checked_out_at = timezone.now()
    borrowing.checked_out_by = staff
    borrowing.save(update_fields=["status", "checked_out_at", "checked_out_by", "updated_at"])
    return borrowing
