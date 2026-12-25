import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the first officer account if there is none. Uses DJANGO_SUPERUSER_USERNAME/PASSWORD when they are set."

    def handle(self, *args, **options):
        if get_user_model().objects.exists():
            return
        password = os.getenv("DJANGO_SUPERUSER_PASSWORD")
        if password:
            try:
                validate_password(password)
            except ValidationError as error:
                raise CommandError("DJANGO_SUPERUSER_PASSWORD is too weak: " + " ".join(error.messages))
        self.stdout.write("Create the first officer account:")
        call_command("createsuperuser", email="", interactive=not password)
