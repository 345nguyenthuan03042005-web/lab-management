
from uuid import uuid4

from django.db import transaction

from apps.borrowings.application.dto import CreateBorrowingDTO
from apps.borrowings.domain.exceptions import (
    BorrowingDomainError,
    BorrowingNotFoundError,
    EquipmentUnavailableError,
)
from apps.borrowings.domain.services import validate_new_borrowing
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing
from apps.equipment.models import Equipment


@transaction.atomic
def execute(dto: CreateBorrowingDTO) -> Borrowing:
    repository = BorrowingRepository()

    borrower = repository.get_user_by_id(dto.borrower_id)
    if borrower is None:
        raise BorrowingNotFoundError("Không tìm thấy tài khoản người mượn.")

    equipment = (
        Equipment.objects.select_for_update()
        .filter(pk=dto.equipment_id)
        .first()
    )
    if equipment is None:
        raise BorrowingNotFoundError("Không tìm thấy thiết bị.")

    has_active = repository.has_active_borrowing(equipment.id)

    validate_new_borrowing(
        borrow_date=dto.borrow_date,
        due_date=dto.due_date,
        equipment_status=equipment.status,
        has_active_borrowing=has_active,
    )

    return repository.create(
        code=f"BM-{uuid4().hex[:12].upper()}",
        borrower=borrower,
        equipment=equipment,
        borrow_date=dto.borrow_date,
        due_date=dto.due_date,
        purpose=dto.purpose.strip(),
        notes=dto.notes.strip(),
        status=Borrowing.Status.PENDING,
    )
