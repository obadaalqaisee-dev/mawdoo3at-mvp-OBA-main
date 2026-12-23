import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create the first officer account if there is none. Uses DJANGO_SUPERUSER_USERNAME/PASSWORD when they are set."

    def handle(self, *args, **options):
        if get_user_model().objects.exists():
            return
        self.stdout.write("Create the first officer account:")
        call_command("createsuperuser", email="", interactive=not os.getenv("DJANGO_SUPERUSER_PASSWORD"))
