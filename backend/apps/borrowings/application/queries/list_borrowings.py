
from apps.borrowings.infrastructure.repositories import BorrowingRepository


def execute(user):
    return BorrowingRepository.list_for_user(user)
