import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("borrowings", "0006_backfill_returnitem_borrowing"),
    ]

    operations = [
        migrations.AlterField(
            model_name="returnitem",
            name="borrowing",
            field=models.ForeignKey(
                db_constraint=False,
                db_index=False,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="return_items",
                to="borrowings.borrowing",
            ),
        ),
    ]
