from django.db import transaction
from django.utils import timezone

from apps.borrowings.domain.exceptions import (
    BorrowingNotFoundError,
    InvalidBorrowingStateError,
    LostEquipmentNotReturnableError,
)
from apps.borrowings.infrastructure.repositories import BorrowingRepository
from apps.borrowings.models import Borrowing, ReturnItem, ReturnReceipt
from apps.equipment.models import Equipment, EquipmentCondition


RETURNABLE_CONDITION_CODES = {
    EquipmentCondition.Code.GOOD,
    EquipmentCondition.Code.DAMAGED,
    EquipmentCondition.Code.NEEDS_INSPECTION,
}


def _ensure_returnable(items):
    if any(item["condition_code"] == EquipmentCondition.Code.LOST for item in items):
        raise LostEquipmentNotReturnableError(
            "A lost asset is an incident, not a physical return. Report and resolve the loss separately."
        )
    if any(item["condition_code"] not in RETURNABLE_CONDITION_CODES for item in items):
        raise InvalidBorrowingStateError("A return condition code is invalid.")


def _validate_return_state(borrowing):
    if borrowing.status not in (
        Borrowing.Status.BORROWED,
        Borrowing.Status.OVERDUE,
        Borrowing.Status.PARTIALLY_RETURNED,
    ):
        raise InvalidBorrowingStateError("Only borrowed or partially returned items can be received.")


def _persist_return(borrowing, staff, selected_items, equipment_by_id, condition_by_code, receipt_notes):
    receipt = ReturnReceipt.objects.create(
        borrowing=borrowing,
        received_by=staff,
        notes=receipt_notes.strip(),
    )
    returned_conditions = []
    for item, values in selected_items:
        condition = condition_by_code[values["condition_code"]]
        ReturnItem.objects.create(
            borrowing=borrowing,
            receipt=receipt,
            borrowing_item=item,
            condition=condition,
            notes=values.get("notes", "").strip(),
        )
        returned_conditions.append(condition.code)

        equipment = equipment_by_id[item.equipment_id]
        equipment.physical_condition = condition
        if condition.code == EquipmentCondition.Code.GOOD:
            equipment.status = Equipment.Status.AVAILABLE
        elif condition.code == EquipmentCondition.Code.DAMAGED:
            equipment.status = Equipment.Status.BROKEN
        else:
            equipment.status = Equipment.Status.UNAVAILABLE
        equipment.save(update_fields=["physical_condition", "status"])

    total_items = Borrowing.objects.get(pk=borrowing.pk).items.count()
    returned_count = ReturnItem.objects.filter(borrowing_item__borrowing_id=borrowing.pk).count()
    if returned_count == total_items:
        borrowing.status = Borrowing.Status.RETURNED
        borrowing.returned_at = timezone.localdate()
        borrowing.received_by = staff
        borrowing.return_condition = (
            Borrowing.ReturnCondition.GOOD
            if all(code == EquipmentCondition.Code.GOOD for code in returned_conditions)
            and not ReturnItem.objects.filter(
                borrowing_item__borrowing_id=borrowing.pk,
            ).exclude(condition__code=EquipmentCondition.Code.GOOD).exists()
            else Borrowing.ReturnCondition.DAMAGED
        )
        if total_items == 1:
            borrowing.return_notes = selected_items[0][1].get("notes", "").strip()
        else:
            borrowing.return_notes = f"All {total_items} items returned; see itemized return receipts."
    else:
        borrowing.status = Borrowing.Status.PARTIALLY_RETURNED

    borrowing.save(
        update_fields=[
            "status",
            "returned_at",
            "received_by",
            "return_condition",
            "return_notes",
            "updated_at",
        ]
    )
    return borrowing


@transaction.atomic
def execute(borrowing_id: int, staff_id: int, condition: str, notes: str = "") -> Borrowing:
    """Backward-compatible scalar return for historical one-equipment clients."""
    values = [{"condition_code": condition, "notes": notes}]
    _ensure_returnable(values)
    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)
    if borrowing is None:
        raise BorrowingNotFoundError("Borrowing was not found.")
    _validate_return_state(borrowing)
    items = repository.get_items_for_update(borrowing)
    if len(items) != 1:
        raise InvalidBorrowingStateError(
            "The legacy return endpoint supports single-item borrowings only; use the itemized return endpoint."
        )
    return _execute_locked(borrowing, staff_id, [(items[0].pk, values[0])], notes)


@transaction.atomic
def execute_items(
    borrowing_id: int,
    staff_id: int,
    items: list[dict],
    receipt_notes: str = "",
) -> Borrowing:
    """Receive selected physical assets as one atomic receipt."""
    if not items:
        raise InvalidBorrowingStateError("At least one item is required in a return receipt.")
    item_ids = [item["borrowing_item_id"] for item in items]
    if len(set(item_ids)) != len(item_ids):
        raise InvalidBorrowingStateError("A borrowing item may appear only once per receipt.")
    _ensure_returnable(items)

    repository = BorrowingRepository()
    borrowing = repository.get_by_id_for_update(borrowing_id)
    if borrowing is None:
        raise BorrowingNotFoundError("Borrowing was not found.")
    _validate_return_state(borrowing)

    borrowing_items = repository.get_items_for_update(borrowing)
    item_by_id = {item.pk: item for item in borrowing_items}
    if any(item_id not in item_by_id for item_id in item_ids):
        raise InvalidBorrowingStateError("Every returned item must belong to this borrowing.")

    already_returned = set(
        ReturnItem.objects.select_for_update()
        .filter(borrowing_item_id__in=item_ids)
        .order_by("borrowing_item_id")
        .values_list("borrowing_item_id", flat=True)
    )
    if already_returned:
        raise InvalidBorrowingStateError("One or more selected items have already been returned.")

    equipment_ids = sorted({item_by_id[item_id].equipment_id for item_id in item_ids})
    equipment_rows = repository.get_equipments_for_update(equipment_ids)
    equipment_by_id = {equipment.pk: equipment for equipment in equipment_rows}
    if len(equipment_by_id) != len(equipment_ids):
        raise BorrowingNotFoundError("One or more equipment records were not found.")
    condition_codes = {item["condition_code"] for item in items}
    condition_by_code = {
        condition.code: condition
        for condition in EquipmentCondition.objects.filter(code__in=condition_codes)
    }
    if condition_by_code.keys() != condition_codes:
        raise InvalidBorrowingStateError("A return condition has not been initialized in the catalog.")

    staff = repository.get_user_by_id(staff_id)
    if staff is None:
        raise BorrowingNotFoundError("Staff account was not found.")
    selected_items = [(item_by_id[item["borrowing_item_id"]], item) for item in items]
    return _persist_return(borrowing, staff, selected_items, equipment_by_id, condition_by_code, receipt_notes)


def _execute_locked(borrowing, staff_id, selected_ids_and_values, receipt_notes):
    repository = BorrowingRepository()
    item_ids = [item_id for item_id, _ in selected_ids_and_values]
    items = repository.get_items_for_update(borrowing)
    item_by_id = {item.pk: item for item in items}
    if any(item_id not in item_by_id for item_id in item_ids):
        raise InvalidBorrowingStateError("The selected item does not belong to this borrowing.")
    already_returned = ReturnItem.objects.select_for_update().filter(borrowing_item_id__in=item_ids).exists()
    if already_returned:
        raise InvalidBorrowingStateError("This borrowing item has already been returned.")
    equipment_ids = sorted({item_by_id[item_id].equipment_id for item_id in item_ids})
    equipment_by_id = {
        equipment.pk: equipment
        for equipment in repository.get_equipments_for_update(equipment_ids)
    }
    if len(equipment_by_id) != len(equipment_ids):
        raise BorrowingNotFoundError("One or more equipment records were not found.")
    condition_codes = {values["condition_code"] for _, values in selected_ids_and_values}
    condition_by_code = {
        condition.code: condition
        for condition in EquipmentCondition.objects.filter(code__in=condition_codes)
    }
    if condition_by_code.keys() != condition_codes:
        raise InvalidBorrowingStateError("A return condition has not been initialized in the catalog.")
    staff = repository.get_user_by_id(staff_id)
    if staff is None:
        raise BorrowingNotFoundError("Staff account was not found.")
    selected_items = [(item_by_id[item_id], values) for item_id, values in selected_ids_and_values]
    return _persist_return(borrowing, staff, selected_items, equipment_by_id, condition_by_code, receipt_notes)
