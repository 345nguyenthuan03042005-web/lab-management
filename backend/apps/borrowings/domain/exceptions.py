
class BorrowingDomainError(Exception):
    """Lỗi nghiệp vụ mượn thiết bị."""


class BorrowingNotFoundError(BorrowingDomainError):
    pass


class InvalidBorrowingStateError(BorrowingDomainError):
    pass


class EquipmentUnavailableError(BorrowingDomainError):
    pass


class PermissionDeniedError(BorrowingDomainError):
    pass


class InvalidBorrowingDateError(BorrowingDomainError):
    pass


class LostEquipmentNotReturnableError(BorrowingDomainError):
    pass
