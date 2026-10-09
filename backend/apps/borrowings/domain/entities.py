@dataclass(frozen=True)
class BorrowingEntity:
    id: int | None 
    code: str 
    borrower_id: int
    equipment_id: int
    borrow_date: date
    due_date: date
    status: str
    purpose: str
    notes: str = ""
    approved_by_id: int | None = None
    requested_at: datetime | None = None
    returned_at: date | None = None