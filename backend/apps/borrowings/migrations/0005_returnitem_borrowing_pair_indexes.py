import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("borrowings", "0004_backfill_legacy_borrowing_items"),
    ]

    operations = [
        migrations.AddField(
            model_name="returnitem",
            name="borrowing",
            field=models.ForeignKey(
                db_constraint=False,
                db_index=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_items",
                to="borrowings.borrowing",
            ),
        ),
        migrations.AddConstraint(
            model_name="borrowingitem",
            constraint=models.UniqueConstraint(
                fields=("borrowing", "id"),
                name="bi_borrowing_id_pair_uq",
            ),
        ),
        migrations.AddConstraint(
            model_name="returnreceipt",
            constraint=models.UniqueConstraint(
                fields=("borrowing", "id"),
                name="rr_borrowing_id_pair_uq",
            ),
        ),
        migrations.AddIndex(
            model_name="returnitem",
            index=models.Index(
                fields=["borrowing", "receipt"],
                name="ri_borr_receipt_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="returnitem",
            index=models.Index(
                fields=["borrowing", "borrowing_item"],
                name="ri_borr_item_idx",
            ),
        ),
    ]
