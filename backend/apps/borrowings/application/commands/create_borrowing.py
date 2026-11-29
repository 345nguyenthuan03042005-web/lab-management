from uuid import uuid4

from django.db import transaction

from apps.borrowings.application.dto import CreateBorrowingDTO
from apps.borrowings.domain.exceptions import (
    BorrowingNotFoundError,
    EquipmentUnavailableError,
)
from apps.borrowings.domain.services import validate_new_borrowing
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing, BorrowingItem


@transaction.atomic
def execute(dto: CreateBorrowingDTO) -> Borrowing:
    repository = BorrowingRepository()
    borrower = repository.get_user_by_id(dto.borrower_id)
    if borrower is None:
        raise BorrowingNotFoundError("Borrower account was not found.")
    if not dto.items:
        raise EquipmentUnavailableError("At least one equipment item is required.")

    equipment_ids = [item.equipment_id for item in dto.items]
    if len(set(equipment_ids)) != len(equipment_ids):
        raise EquipmentUnavailableError("The same equipment cannot appear twice in one borrowing.")

    # Lock every equipment row in stable PK order to serialize competing requests.
    locked_equipment = repository.get_equipments_for_update(equipment_ids)
    equipment_by_id = {equipment.pk: equipment for equipment in locked_equipment}
    if len(equipment_by_id) != len(set(equipment_ids)):
        raise BorrowingNotFoundError("One or more equipment records were not found.")

    for equipment_id in equipment_ids:
        equipment = equipment_by_id[equipment_id]
        validate_new_borrowing(
            borrow_date=dto.borrow_date,
            due_date=dto.due_date,
            equipment_status=equipment.status,
            has_active_borrowing=repository.has_active_borrowing(equipment_id),
        )

    borrowing = repository.create(
        code=f"BM-{uuid4().hex[:12].upper()}",
        borrower=borrower,
        # Keep the old single-equipment field as a compatibility projection.
        equipment=equipment_by_id[equipment_ids[0]],
        borrow_date=dto.borrow_date,
        due_date=dto.due_date,
        purpose=dto.purpose.strip(),
        notes=dto.notes.strip(),
        status=Borrowing.Status.PENDING,
    )
    for item in dto.items:
        BorrowingItem.objects.create(
            borrowing=borrowing,
            equipment=equipment_by_id[item.equipment_id],
            notes=item.notes.strip(),
        )
    return borrowing
