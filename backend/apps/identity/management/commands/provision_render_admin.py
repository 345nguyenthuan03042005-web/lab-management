import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction


class Command(BaseCommand):
    help = "Create the first LabSpace admin from Render environment variables."

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.getenv("LABSPACE_ADMIN_USERNAME", "").strip()
        email = os.getenv("LABSPACE_ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("LABSPACE_ADMIN_PASSWORD", "")
        if not any((username, email, password)):
            return
        if not all((username, email, password)):
            raise CommandError("Set LABSPACE_ADMIN_USERNAME, LABSPACE_ADMIN_EMAIL and LABSPACE_ADMIN_PASSWORD together.")

        users = get_user_model()
        admin = users.objects.select_for_update().filter(username__iexact=username).first()
        if admin is not None:
            if not (admin.is_active and admin.is_staff and admin.is_superuser):
                raise CommandError("The configured username already belongs to a regular or inactive account.")
        else:
            if users.objects.filter(email__iexact=email).exists():
                raise CommandError("The configured email already belongs to another account.")
            admin = users(username=username, email=email)
            try:
                validate_email(email)
                admin._meta.get_field("username").clean(username, admin)
                validate_password(password, admin)
            except ValidationError as exc:
                raise CommandError(" ".join(exc.messages)) from exc
            admin = users.objects.create_superuser(username=username, email=email, password=password)

        call_command("bootstrap_labspace_admin", admin.username, stdout=self.stdout)
