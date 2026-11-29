from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

from apps.equipment.models import EquipmentCondition


EXPECTED_DATABASE = "test_labspace_stage4a_migration_trial"
EXPECTED_HOST = "127.0.0.1"
EXPECTED_PORT = "3307"
EXPECTED_MYSQL_PREFIX = "8.4.13"

CONDITION_DEFAULTS = (
    (EquipmentCondition.Code.GOOD, "T\u1ed1t"),
    (EquipmentCondition.Code.DAMAGED, "H\u01b0 h\u1ecfng"),
    (EquipmentCondition.Code.LOST, "M\u1ea5t"),
    (EquipmentCondition.Code.NEEDS_INSPECTION, "C\u1ea7n ki\u1ec3m tra"),
)


class Command(BaseCommand):
    help = "Idempotently create missing EquipmentCondition rows on the approved MySQL test database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--database",
            default="default",
            help="Database alias (the connection must still match the approved test target).",
        )

    def handle(self, *args, **options):
        alias = options["database"]
        if alias not in connections:
            raise CommandError(f"Unknown database alias: {alias}")

        connection = connections[alias]
        config = connection.settings_dict
        if (
            connection.vendor != "mysql"
            or config.get("ENGINE") != "django.db.backends.mysql"
            or config.get("HOST") != EXPECTED_HOST
            or str(config.get("PORT")) != EXPECTED_PORT
            or config.get("NAME") != EXPECTED_DATABASE
        ):
            raise CommandError(
                "Refusing to seed EquipmentCondition: database settings do not match "
                "the approved MySQL test target."
            )

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT VERSION(), DATABASE(), @@port")
                version, database_name, port = cursor.fetchone()
        except Exception as exc:
            raise CommandError("Could not verify the configured test database identity.") from exc

        if (
            not str(version).startswith(EXPECTED_MYSQL_PREFIX)
            or database_name != EXPECTED_DATABASE
            or str(port) != EXPECTED_PORT
        ):
            raise CommandError("Refusing to seed: connected MySQL identity did not match the approved test target.")

        created_count = 0
        existing_count = 0
        with transaction.atomic(using=alias):
            manager = EquipmentCondition.objects.using(alias)
            for code, name in CONDITION_DEFAULTS:
                _, created = manager.get_or_create(
                    code=code,
                    defaults={"name": name, "description": ""},
                )
                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"EquipmentCondition seed complete: created={created_count}, already_present={existing_count}."
            )
        )
