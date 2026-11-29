"""Dry-run-first Permission catalog provisioner; never invoked at app startup."""
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

from apps.identity.models import Permission
from apps.identity.permission_catalog import PERMISSION_CATALOG


class Command(BaseCommand):
    help = "Đối chiếu/cấp Permission catalog; mặc định chỉ dry-run, không sửa RolePermission."

    def add_arguments(self, parser):
        parser.add_argument("--expect-database", required=True)
        parser.add_argument("--expect-host", required=True)
        parser.add_argument("--expect-port", required=True)
        parser.add_argument("--apply", action="store_true", help="Tạo Permission còn thiếu sau khi xác minh đích.")

    def handle(self, *args, **options):
        connection = connections["default"]
        config = connection.settings_dict
        expected = (options["expect_database"], options["expect_host"], str(options["expect_port"]))
        configured = (str(config.get("NAME", "")), str(config.get("HOST", "")), str(config.get("PORT", "")))
        if configured != expected:
            raise CommandError("Target guard không khớp cấu hình database; đã dừng.")
        if connection.vendor != "mysql":
            raise CommandError("Chỉ hỗ trợ MySQL; đã dừng.")

        # Query only after explicit target confirmation. --apply is an additional opt-in.
        created = existing = conflicts = missing = 0
        errors = 0
        with transaction.atomic():
            for item in PERMISSION_CATALOG:
                defaults = {"name": item.name, "description": item.description, "module": item.module}
                current = Permission.objects.filter(code=item.code).first()
                if current is None:
                    if options["apply"]:
                        try:
                            with transaction.atomic():
                                _, was_created = Permission.objects.get_or_create(code=item.code, defaults=defaults)
                        except Exception:
                            errors += 1
                            continue
                        created += int(was_created)
                        existing += int(not was_created)
                    else:
                        missing += 1
                        self.stdout.write(f"MISSING: {item.code}")
                elif all(getattr(current, key) == value for key, value in defaults.items()):
                    existing += 1
                else:
                    conflicts += 1
                    self.stdout.write(self.style.WARNING(f"CONFLICT: {item.code}; giữ nguyên metadata hiện có"))
        self.stdout.write(
            f"{'APPLY' if options['apply'] else 'DRY-RUN'}: created={created}, existing={existing}, "
            f"missing={missing}, conflict={conflicts}, error={errors}; RolePermission untouched."
        )
