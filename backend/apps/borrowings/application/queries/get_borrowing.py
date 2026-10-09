
from apps.borrowings.domain.exceptions import BorrowingNotFoundError
from apps.borrowings.domain.policies import ensure_can_view
from apps.borrowings.infrastructure.repositories import BorrowingRepository


def execute(borrowing_id: int, user):
    repository = BorrowingRepository()
    borrowing = repository.get_by_id(borrowing_id)

    if borrowing is None:
        raise BorrowingNotFoundError("Không tìm thấy phiếu mượn.")

    ensure_can_view(
        borrower_id=borrowing.borrower_id,
        current_user_id=user.pk,
        is_staff=user.is_staff or user.is_superuser,
    )

    return borrowing
