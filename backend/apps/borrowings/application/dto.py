
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CreateBorrowingItemDTO:
    equipment_id: int
    notes: str = ""


@dataclass(frozen=True)
class CreateBorrowingDTO:
    borrower_id: int
    items: tuple[CreateBorrowingItemDTO, ...]
    borrow_date: date
    due_date: date
    purpose: str
    notes: str = ""
