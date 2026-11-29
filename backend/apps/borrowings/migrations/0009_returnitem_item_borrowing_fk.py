from django.db import migrations

from apps.borrowings.migration_operations import AddCompositeForeignKey


class Migration(migrations.Migration):
    # Keep each non-transactional MySQL DDL statement independently resumable.
    atomic = False

    dependencies = [
        ("borrowings", "0008_returnitem_receipt_borrowing_fk"),
    ]

    operations = [
        AddCompositeForeignKey(
            table="borrowings_returnitem",
            name="returnitem_item_borrowing_fk",
            columns=("borrowing_id", "borrowing_item_id"),
            referenced_table="borrowings_borrowingitem",
            referenced_columns=("borrowing_id", "id"),
        ),
    ]
