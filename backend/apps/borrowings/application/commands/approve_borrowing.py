from django.db import transaction

from apps.borrowings.domain.exceptions import (
    BorrowingNotFoundError,
    EquipmentUnavailableError,
)
from apps.borrowings.domain.policies import ensure_can_approve
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment


@transaction.atomic
def execute(borrowing_id: int, approver_id: int) -> Borrowing:
    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)
    if borrowing is None:
        raise BorrowingNotFoundError("Borrowing was not found.")
    ensure_can_approve(borrowing.status)

    items = repository.get_items_for_update(borrowing)
    equipment_ids = sorted({item.equipment_id for item in items})
    equipment_rows = repository.get_equipments_for_update(equipment_ids)
    equipment_by_id = {equipment.pk: equipment for equipment in equipment_rows}
    if len(equipment_by_id) != len(equipment_ids):
        raise BorrowingNotFoundError("One or more equipment records were not found.")

    for equipment_id in equipment_ids:
        equipment = equipment_by_id[equipment_id]
        if equipment.status != Equipment.Status.AVAILABLE:
            raise EquipmentUnavailableError("Every equipment item must be available before approval.")
        if repository.has_active_borrowing(equipment_id, exclude_borrowing_id=borrowing.pk):
            raise EquipmentUnavailableError("An equipment item is reserved by another active borrowing.")

    approver = repository.get_user_by_id(approver_id)
    if approver is None:
        raise BorrowingNotFoundError("Approver account was not found.")

    borrowing.status = Borrowing.Status.APPROVED
    borrowing.approved_by = approver
    repository.save(borrowing, update_fields=["status", "approved_by", "updated_at"])
    return borrowing
