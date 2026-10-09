
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CreateBorrowingDTO:
    borrower_id: int
    equipment_id: int
    borrow_date: date
    due_date: date
    purpose: str
    notes: str = ""
