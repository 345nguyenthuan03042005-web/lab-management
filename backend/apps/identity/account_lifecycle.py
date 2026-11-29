"""Pure account lifecycle policy; persistence awaits an approved schema migration."""
from enum import StrEnum


class AccountState(StrEnum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"
    DISABLED = "DISABLED"
    LEGACY_REVIEW = "LEGACY_REVIEW"


TRANSITIONS = {
    AccountState.PENDING_APPROVAL: frozenset({AccountState.ACTIVE, AccountState.REJECTED}),
    AccountState.ACTIVE: frozenset({AccountState.DISABLED}),
    AccountState.REJECTED: frozenset(),
    AccountState.DISABLED: frozenset({AccountState.ACTIVE}),
    AccountState.LEGACY_REVIEW: frozenset({AccountState.ACTIVE, AccountState.DISABLED, AccountState.REJECTED}),
}


class InvalidLifecycleTransition(ValueError):
    pass


def validate_transition(current, target, *, reviewed=False):
    """Validate a reviewed transition without inferring lifecycle from is_active."""
    try:
        current, target = AccountState(current), AccountState(target)
    except ValueError as exc:
        raise InvalidLifecycleTransition("Unknown account lifecycle state.") from exc
    if target not in TRANSITIONS[current]:
        raise InvalidLifecycleTransition(f"Transition {current.value} -> {target.value} is not allowed.")
    if current in {AccountState.DISABLED, AccountState.LEGACY_REVIEW} and not reviewed:
        raise InvalidLifecycleTransition("This transition requires an explicit account review.")
    return target


def password_reset_allowed(state):
    """Only ACTIVE reset is runtime-supported until lifecycle persistence exists."""
    try:
        return AccountState(state) is AccountState.ACTIVE
    except ValueError:
        return False
