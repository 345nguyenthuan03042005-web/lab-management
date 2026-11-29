from django.db import migrations

from apps.borrowings.migration_operations import AddCompositeForeignKey


class Migration(migrations.Migration):
    # MySQL ALTER TABLE implicitly commits and cannot run inside Django's
    # transaction guard for non-rollbackable DDL.
    atomic = False

    dependencies = [
        ("borrowings", "0007_enforce_returnitem_borrowing_not_null"),
    ]

    operations = [
        AddCompositeForeignKey(
            table="borrowings_returnitem",
            name="returnitem_receipt_borrowing_fk",
            columns=("borrowing_id", "receipt_id"),
            referenced_table="borrowings_returnreceipt",
            referenced_columns=("borrowing_id", "id"),
        ),
    ]
