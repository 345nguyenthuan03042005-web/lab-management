
from django.db import transaction

from apps.borrowings.domain.exceptions import (
    BorrowingNotFoundError,
    PermissionDeniedError,
)
from apps.borrowings.domain.policies import ensure_can_cancel
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing


@transaction.atomic
def execute(
    borrowing_id: int,
    current_user_id: int,
    is_staff: bool,
) -> Borrowing:
    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)

    if borrowing is None:
        raise BorrowingNotFoundError("Không tìm thấy phiếu mượn.")

    if borrowing.borrower_id != current_user_id and not is_staff:
        raise PermissionDeniedError(
            "Bạn không có quyền hủy phiếu mượn này."
        )

    ensure_can_cancel(borrowing.status, requester_is_staff=is_staff)

    borrowing.status = Borrowing.Status.CANCELLED
    repository.save(
        borrowing,
        update_fields=["status", "updated_at"],
    )

    return borrowing
