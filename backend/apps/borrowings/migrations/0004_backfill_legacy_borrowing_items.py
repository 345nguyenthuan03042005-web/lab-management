from datetime import datetime, time

from django.db import migrations
from django.utils import timezone


def backfill_legacy_borrowing_items(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    Borrowing = apps.get_model("borrowings", "Borrowing")
    BorrowingItem = apps.get_model("borrowings", "BorrowingItem")
    ReturnReceipt = apps.get_model("borrowings", "ReturnReceipt")
    ReturnItem = apps.get_model("borrowings", "ReturnItem")
    EquipmentCondition = apps.get_model("equipment", "EquipmentCondition")

    conditions = {
        row.code: row.pk
        for row in EquipmentCondition.objects.using(db_alias).filter(
            code__in=("GOOD", "DAMAGED", "NEEDS_INSPECTION")
        )
    }
    inspection_condition_id = conditions.get("NEEDS_INSPECTION")
    if inspection_condition_id is None:
        raise RuntimeError("Equipment condition NEEDS_INSPECTION must be seeded before legacy backfill.")

    borrowings = Borrowing.objects.using(db_alias).order_by("pk").iterator(chunk_size=500)
    for borrowing in borrowings:
        existing_items = list(
            BorrowingItem.objects.using(db_alias)
            .filter(borrowing_id=borrowing.pk)
            .order_by("pk")[:2]
        )
        if len(existing_items) > 1:
            continue
        if existing_items:
            item = existing_items[0]
            if item.equipment_id != borrowing.equipment_id:
                continue
        else:
            item, _ = BorrowingItem.objects.using(db_alias).get_or_create(
                borrowing_id=borrowing.pk,
                equipment_id=borrowing.equipment_id,
                defaults={"notes": borrowing.notes or ""},
            )

        if borrowing.status != "RETURNED":
            continue
        if ReturnItem.objects.using(db_alias).filter(borrowing_item_id=item.pk).exists():
            continue

        receipt = (
            ReturnReceipt.objects.using(db_alias)
            .filter(borrowing_id=borrowing.pk)
            .order_by("-received_at", "-pk")
            .first()
        )
        if receipt is None:
            received_at = borrowing.updated_at or borrowing.created_at or timezone.now()
            if borrowing.returned_at:
                received_at = timezone.make_aware(
                    datetime.combine(borrowing.returned_at, time.min),
                    timezone.get_default_timezone(),
                )
            receipt = ReturnReceipt.objects.using(db_alias).create(
                borrowing_id=borrowing.pk,
                received_by_id=borrowing.received_by_id,
                received_at=received_at,
                notes=borrowing.return_notes or "",
            )

        condition_id = conditions.get(borrowing.return_condition, inspection_condition_id)
        item_notes = borrowing.return_notes or ""
        if borrowing.return_condition not in ("GOOD", "DAMAGED"):
            item_notes = (item_notes + " Legacy return condition was unavailable; inspect physical condition.").strip()
        ReturnItem.objects.using(db_alias).create(
            receipt_id=receipt.pk,
            borrowing_item_id=item.pk,
            condition_id=condition_id,
            notes=item_notes[:500],
        )


class Migration(migrations.Migration):
    dependencies = [
        ("borrowings", "0003_alter_borrowing_options_alter_borrowing_status_and_more"),
        ("equipment", "0004_seed_equipment_conditions"),
    ]

    operations = [
        migrations.RunPython(
            backfill_legacy_borrowing_items,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
