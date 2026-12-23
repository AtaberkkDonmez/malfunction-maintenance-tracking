import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User

DEMO_ACCOUNTS = [
    ("demo.yonetici", User.Role.MANAGER),
    ("demo.teknisyen", User.Role.TECHNICIAN),
    ("demo.personel", User.Role.STAFF),
]

EXTRA_USERS = [
    ("teknisyen.1", User.Role.TECHNICIAN),
    ("teknisyen.2", User.Role.TECHNICIAN),
    ("personel.1", User.Role.STAFF),
    ("personel.2", User.Role.STAFF),
]


class Command(BaseCommand):
    help = "Demo hesaplarını ve ek kullanıcıları oluşturur."

    def add_arguments(self, parser):
        parser.add_argument(
            "--writable",
            action="store_true",
            help="Demo hesaplarını yazılabilir yapar. Yalnızca DATABASE_URL tanımlı değilken kullanılabilir.",
        )

    def handle(self, *args, **options):
        writable = options["writable"]
        if writable and os.environ.get("DATABASE_URL"):
            raise CommandError("--writable yalnızca yerelde, DATABASE_URL tanımlı değilken kullanılabilir.")

        password = os.environ.get("DEMO_PASSWORD", "")
        if not password:
            raise CommandError("DEMO_PASSWORD tanımlı değil.")

        with transaction.atomic():
            for username, role in DEMO_ACCOUNTS:
                self._upsert_user(username, role, password, is_demo=not writable, is_active=True)
            for username, role in EXTRA_USERS:
                self._upsert_user(username, role, password, is_demo=False, is_active=False)

        self.stdout.write(self.style.SUCCESS("Kullanıcılar hazır."))

    def _upsert_user(self, username, role, password, is_demo, is_active):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"role": role, "is_demo": is_demo, "is_active": is_active},
        )
        if created:
            user.set_password(password)
            user.save()
        else:
            user.role = role
            user.is_demo = is_demo
            user.is_active = is_active
            user.save(update_fields=["role", "is_demo", "is_active"])
        return user
