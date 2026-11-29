
from apps.borrowings.domain.exceptions import BorrowingNotFoundError
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.identity.rbac import has_lab_permission


def execute(borrowing_id: int, user):
    repository = BorrowingRepository()
    queryset = repository.get_queryset()
    if not has_lab_permission(user, "borrowings.view_all"):
        queryset = queryset.filter(borrower_id=user.pk)
    borrowing = queryset.filter(pk=borrowing_id).first()

    if borrowing is None:
        raise BorrowingNotFoundError("Không tìm thấy phiếu mượn.")

    return borrowing
