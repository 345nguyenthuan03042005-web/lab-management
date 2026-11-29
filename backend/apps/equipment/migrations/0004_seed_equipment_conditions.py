from django.db import migrations


CONDITIONS = (
    ("GOOD", "Tốt"),
    ("DAMAGED", "Hư hỏng"),
    ("LOST", "Mất"),
    ("NEEDS_INSPECTION", "Cần kiểm tra"),
)


def seed_equipment_conditions(apps, schema_editor):
    EquipmentCondition = apps.get_model("equipment", "EquipmentCondition")
    manager = EquipmentCondition.objects.using(schema_editor.connection.alias)
    for code, name in CONDITIONS:
        manager.get_or_create(code=code, defaults={"name": name, "description": ""})


class Migration(migrations.Migration):
    dependencies = [("equipment", "0003_equipmentcondition_equipmentlocation_incidentreport_and_more")]

    operations = [
        migrations.RunPython(seed_equipment_conditions, reverse_code=migrations.RunPython.noop),
    ]
