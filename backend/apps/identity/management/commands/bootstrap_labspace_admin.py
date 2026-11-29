from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.identity.models import AuditLog, Permission, Role, RolePermission, UserProfile
from apps.identity.permission_catalog import PERMISSION_CATALOG


ROLE_NAME = "LabSpace Administrator"
ROLE_DESCRIPTION = "Managed by the bootstrap_labspace_admin command."


class Command(BaseCommand):
    help = "Set up a LabSpace administrator profile for an existing Django superuser."
    requires_migrations_checks = True

    def add_arguments(self, parser):
        parser.add_argument("username", help="Username of an active Django superuser.")

    @transaction.atomic
    def handle(self, *args, **options):
        user_model = get_user_model()
        try:
            user = user_model.objects.select_for_update().get(username=options["username"])
        except user_model.DoesNotExist as exc:
            raise CommandError("User not found in the configured database.") from exc
        if not (user.is_active and user.is_staff and user.is_superuser):
            raise CommandError("The account must already be an active Django superuser.")

        role, _ = Role.objects.select_for_update().get_or_create(
            name=ROLE_NAME,
            defaults={"description": ROLE_DESCRIPTION},
        )
        if not role.is_active or role.description != ROLE_DESCRIPTION:
            raise CommandError("The bootstrap administrator role already exists with a different configuration.")

        granted_codes = set(role.permissions.values_list("code", flat=True))
        missing = [definition for definition in PERMISSION_CATALOG if definition.code not in granted_codes]
        if missing and role.user_profiles.exclude(user__is_superuser=True).exists():
            raise CommandError("The bootstrap role is assigned to accounts that are not Django superusers.")

        for definition in missing:
            permission, _ = Permission.objects.get_or_create(
                code=definition.code,
                defaults={
                    "name": definition.name,
                    "description": definition.description,
                    "module": definition.module,
                },
            )
            RolePermission.objects.create(role=role, permission=permission)

        profile, created = UserProfile.objects.select_for_update().get_or_create(
            user=user,
            defaults={
                "role": role,
                "user_type": UserProfile.UserType.ADMIN,
                "full_name": user.get_full_name() or user.get_username(),
            },
        )
        before = {} if created else {"role_id": profile.role_id, "user_type": profile.user_type}
        profile_changed = profile.role_id != role.pk or profile.user_type != UserProfile.UserType.ADMIN
        if profile_changed:
            profile.role = role
            profile.user_type = UserProfile.UserType.ADMIN
            profile.save(update_fields=["role", "user_type", "updated_at"])

        if created or profile_changed or missing:
            AuditLog.objects.create(
                action="identity.superuser.bootstrap",
                content_type=ContentType.objects.get_for_model(user_model),
                object_id=str(user.pk),
                before_data=before,
                after_data={
                    "role_id": role.pk,
                    "user_type": profile.user_type,
                    "permissions_added": [definition.code for definition in missing],
                },
            )

        self.stdout.write(self.style.SUCCESS("LabSpace administrator profile is ready."))
