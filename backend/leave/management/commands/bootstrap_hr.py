import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the first HR account from environment variables, if configured"

    def handle(self, *args, **options):
        username = os.getenv("INITIAL_HR_USERNAME", "").strip()
        password = os.getenv("INITIAL_HR_PASSWORD", "")
        if not username and not password:
            return
        if not username or not password:
            raise CommandError("Both INITIAL_HR_USERNAME and INITIAL_HR_PASSWORD are required")

        User = get_user_model()
        existing_user = User.objects.filter(username=username).first()
        if existing_user:
            if not existing_user.is_staff:
                raise CommandError(f"Existing account {username!r} is not an HR account")
            return

        User.objects.create_user(username=username, password=password, is_staff=True)
        self.stdout.write(self.style.SUCCESS(f"Created initial HR account: {username}"))
