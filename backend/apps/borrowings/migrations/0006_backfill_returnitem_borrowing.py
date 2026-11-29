from django.db import migrations
from django.db.models import F, Q


def audit_and_backfill_returnitem_borrowing(apps, schema_editor):
    db_alias = schema_editor.connection.alias
    ReturnItem = apps.get_model("borrowings", "ReturnItem")
    items = ReturnItem.objects.using(db_alias)

    invalid = items.filter(
        Q(receipt__isnull=True)
        | Q(borrowing_item__isnull=True)
        | ~Q(receipt__borrowing_id=F("borrowing_item__borrowing_id"))
        | (
            Q(borrowing_id__isnull=False)
            & ~Q(borrowing_id=F("receipt__borrowing_id"))
        )
    )
    invalid_count = invalid.count()
    if invalid_count:
        sample = list(
            invalid.order_by("pk")
            .values_list("pk", "receipt__borrowing_id", "borrowing_item__borrowing_id", "borrowing_id")[:10]
        )
        raise RuntimeError(
            "ReturnItem cross-parent audit failed: "
            f"{invalid_count} row(s) cannot be backfilled without guessing; "
            f"sample (return_item_id, receipt_borrowing_id, item_borrowing_id, stored_borrowing_id)={sample}. "
            "No rows were changed. Resolve the data through an approved plan, then retry this migration."
        )

    batch = []
    for item in (
        items.filter(borrowing_id__isnull=True)
        .select_related("receipt")
        .order_by("pk")
        .iterator(chunk_size=500)
    ):
        item.borrowing_id = item.receipt.borrowing_id
        batch.append(item)
        if len(batch) >= 500:
            items.bulk_update(batch, ["borrowing"])
            batch.clear()
    if batch:
        items.bulk_update(batch, ["borrowing"])

    null_count = items.filter(borrowing_id__isnull=True).count()
    mismatch_count = items.exclude(
        receipt__borrowing_id=F("borrowing_id"),
    ).count() + items.exclude(
        borrowing_item__borrowing_id=F("borrowing_id"),
    ).count()
    if null_count or mismatch_count:
        raise RuntimeError(
            "ReturnItem backfill verification failed: "
            f"NULL borrowing_id rows={null_count}, parent mismatch checks={mismatch_count}. "
            "The migration transaction will roll back."
        )


class Migration(migrations.Migration):
    atomic = True

    dependencies = [
        ("borrowings", "0005_returnitem_borrowing_pair_indexes"),
    ]

    operations = [
        migrations.RunPython(
            audit_and_backfill_returnitem_borrowing,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
