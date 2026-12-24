import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.demo_data import seed_faults, seed_maintenance
from accounts.models import User
from devices.models import Device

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

DEVICES = [
    ("JEN-001", "Yedek jeneratör 1", Device.Category.POWER, "Enerji binası", "GEN-5521", Device.Status.ACTIVE),
    ("JEN-002", "Yedek jeneratör 2", Device.Category.POWER, "Enerji binası", "GEN-5522", Device.Status.ACTIVE),
    ("UPS-001", "Kesintisiz güç kaynağı", Device.Category.POWER, "Sunucu odası", "UPS-9013", Device.Status.ACTIVE),
    ("SW-001", "Omurga anahtarı", Device.Category.NETWORK, "Sunucu odası", "SW-7701", Device.Status.ACTIVE),
    ("SW-002", "Kat anahtarı A blok", Device.Category.NETWORK, "A blok kat 1", "SW-7702", Device.Status.ACTIVE),
    ("AP-001", "Kablosuz erişim noktası A blok", Device.Category.NETWORK, "A blok kat 2", "", Device.Status.OUT_OF_SERVICE),
    ("OSC-001", "Osiloskop", Device.Category.MEASUREMENT, "Ölçüm laboratuvarı", "OSC-3301", Device.Status.ACTIVE),
    ("MUL-001", "Dijital multimetre", Device.Category.MEASUREMENT, "Ölçüm laboratuvarı", "MUL-1122", Device.Status.ACTIVE),
    ("TERM-001", "Termal kamera", Device.Category.MEASUREMENT, "Bakım atölyesi", "", Device.Status.RETIRED),
    ("PRES-001", "Hidrolik pres", Device.Category.PRODUCTION, "Üretim hattı 1", "PRS-4401", Device.Status.ACTIVE),
    ("PRES-002", "Kaynak robotu", Device.Category.PRODUCTION, "Üretim hattı 2", "PRS-4402", Device.Status.ACTIVE),
    ("KONV-001", "Konveyör bandı", Device.Category.PRODUCTION, "Üretim hattı 1", "", Device.Status.OUT_OF_SERVICE),
    ("SRV-001", "Uygulama sunucusu", Device.Category.IT, "Sunucu odası", "SRV-2201", Device.Status.ACTIVE),
    ("SRV-002", "Yedekleme sunucusu", Device.Category.IT, "Sunucu odası", "SRV-2202", Device.Status.ACTIVE),
    ("YAZ-001", "Ağ yazıcısı", Device.Category.OTHER, "A blok kat 1", "", Device.Status.ACTIVE),
]


class Command(BaseCommand):
    help = "Demo hesaplarını ve kurgusal demo verisini oluşturur."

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
                # Demo parolası herkese açık. Bu hesaplar salt okunur olmadığı için parola almaz;
                # biri sonradan etkinleştirilse bile o parolayla giriş yapılamaz.
                self._upsert_user(username, role, None, is_demo=False, is_active=False)
            for code, name, category, location, serial_number, status in DEVICES:
                # Var olan cihaza dokunulmaz; yönetici düzenlemiş olabilir.
                Device.objects.get_or_create(
                    code=code,
                    defaults={
                        "name": name,
                        "category": category,
                        "location": location,
                        "serial_number": serial_number,
                        "status": status,
                    },
                )
            seed_faults()
            seed_maintenance()

        self.stdout.write(self.style.SUCCESS("Demo verisi hazır."))

    def _upsert_user(self, username, role, password, is_demo, is_active):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"role": role, "is_demo": is_demo, "is_active": is_active},
        )
        user.role = role
        user.is_demo = is_demo
        user.is_active = is_active
        user.set_password(password)  # None, kullanılamaz parola atar.
        user.save()
        return user
