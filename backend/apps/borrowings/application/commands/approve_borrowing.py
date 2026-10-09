
from django.db import transaction

from apps.borrowings.domain.exceptions import BorrowingNotFoundError
from apps.borrowings.domain.policies import ensure_can_approve
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing


@transaction.atomic
def execute(borrowing_id: int, approver_id: int) -> Borrowing:
    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)

    if borrowing is None:
        raise BorrowingNotFoundError("Không tìm thấy phiếu mượn.")

    ensure_can_approve(borrowing.status)

    approver = repository.get_user_by_id(approver_id)
    if approver is None:
        raise BorrowingNotFoundError("Không tìm thấy tài khoản người duyệt.")

    borrowing.status = Borrowing.Status.APPROVED
    borrowing.approved_by = approver
    repository.save(
        borrowing,
        update_fields=["status", "approved_by", "updated_at"],
    )

    return borrowing
