from .exceptions import InvalidBorrowingDateError, InvalidBorrowingStateError, PermissionDeniedError

ACTIVE_STATUSES = ("PENDING", "APPROVED", "BORROWED", "PARTIALLY_RETURNED", "OVERDUE")


def validate_borrowing_dates(borrow_date, due_date):
    if due_date < borrow_date:
        raise InvalidBorrowingDateError("Ngày trả dự kiến không được trước ngày mượn.")


def ensure_can_approve(status: str) -> None:
    if status != "PENDING":
        raise InvalidBorrowingStateError("Chỉ phiếu đang chờ duyệt mới được duyệt.")


def ensure_can_cancel(status: str, requester_is_staff: bool = False) -> None:
    if status == "APPROVED" and not requester_is_staff:
        raise PermissionDeniedError("Phiếu đã duyệt chỉ có thể được hủy bởi người có quyền quản lý phiếu.")
    if status not in {"PENDING", "APPROVED"}:
        raise InvalidBorrowingStateError("Chỉ phiếu đang chờ duyệt hoặc đã duyệt mới được hủy.")


def ensure_can_view(borrower_id: int, current_user_id: int, is_staff: bool) -> None:
    if borrower_id != current_user_id and not is_staff:
        raise PermissionDeniedError("Bạn không có quyền xem phiếu mượn này.")
