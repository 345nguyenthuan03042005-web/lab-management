
from .exceptions import EquipmentUnavailableError
from .policies import ACTIVE_STATUSES, validate_borrowing_dates


def validate_new_borrowing(
    borrow_date,
    due_date,
    equipment_status: str,
    has_active_borrowing: bool,
) -> None:
    validate_borrowing_dates(borrow_date, due_date)

    if equipment_status != "AVAILABLE":
        raise EquipmentUnavailableError(
            "Thiết bị hiện không ở trạng thái sẵn sàng cho mượn."
        )

    if has_active_borrowing:
        raise EquipmentUnavailableError(
            "Thiết bị đã có phiếu mượn đang xử lý hoặc chưa hoàn tất."
        )


def is_active_status(status: str) -> bool:
    return status in ACTIVE_STATUSES
