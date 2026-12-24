"""seed_demo için kurgusal arıza ve bakım verisi."""
from datetime import timedelta

from django.utils import timezone

from accounts.models import User
from devices.models import Device
from faults.models import Fault, FaultEvent
from maintenance.models import MaintenancePlan, MaintenanceRecord

Priority = Fault.Priority
Status = Fault.Status
Kind = FaultEvent.Kind

MANAGER = "demo.yonetici"
# Devam eden işler yalnızca giriş yapabilen teknisyene atanır.
ACTIVE_TECHNICIAN = "demo.teknisyen"
TECHNICIANS = [ACTIVE_TECHNICIAN, "teknisyen.1", "teknisyen.2"]
REPORTERS = ["demo.personel", "personel.1", "personel.2"]

# (cihaz, başlık, öncelik, durum, kaç gün önce)
FAULTS = [
    ("JEN-001", "Jeneratör otomatik devreye girmiyor", Priority.CRITICAL, Status.OPEN, 2),
    ("SW-001", "Omurga anahtarında port hataları", Priority.HIGH, Status.OPEN, 3),
    ("YAZ-001", "Yazıcı kâğıt sıkıştırıyor", Priority.LOW, Status.OPEN, 4),
    ("AP-001", "Kablosuz bağlantı sürekli kopuyor", Priority.MEDIUM, Status.OPEN, 6),
    ("OSC-001", "Osiloskop ekranında titreme", Priority.MEDIUM, Status.OPEN, 8),
    ("KONV-001", "Konveyör bandı yana kayıyor", Priority.HIGH, Status.OPEN, 9),
    ("SRV-002", "Yedekleme işi yarıda kalıyor", Priority.HIGH, Status.OPEN, 12),
    ("MUL-001", "Multimetre ölçüm probu temassız", Priority.LOW, Status.OPEN, 15),
    ("UPS-001", "Güç kaynağı akü uyarısı veriyor", Priority.CRITICAL, Status.ASSIGNED, 2),
    ("PRES-001", "Pres hidrolik yağ kaçırıyor", Priority.HIGH, Status.ASSIGNED, 4),
    ("SRV-001", "Sunucu fanı yüksek sesle çalışıyor", Priority.MEDIUM, Status.ASSIGNED, 5),
    ("SW-002", "Kat anahtarı yeniden başlıyor", Priority.HIGH, Status.ASSIGNED, 7),
    ("JEN-002", "Jeneratör yakıt göstergesi hatalı", Priority.LOW, Status.ASSIGNED, 11),
    ("YAZ-001", "Yazıcı ağda görünmüyor", Priority.MEDIUM, Status.ASSIGNED, 14),
    ("PRES-002", "Kaynak robotu eksen hatası veriyor", Priority.CRITICAL, Status.IN_PROGRESS, 3),
    ("KONV-001", "Konveyör motoru aşırı ısınıyor", Priority.HIGH, Status.IN_PROGRESS, 5),
    ("JEN-001", "Jeneratör soğutma suyu eksiliyor", Priority.MEDIUM, Status.IN_PROGRESS, 8),
    ("AP-001", "Erişim noktası güç alamıyor", Priority.MEDIUM, Status.IN_PROGRESS, 10),
    ("SRV-001", "Uygulama sunucusunda disk uyarısı", Priority.HIGH, Status.IN_PROGRESS, 13),
    ("OSC-001", "Osiloskop kanal 2 sinyal vermiyor", Priority.LOW, Status.IN_PROGRESS, 18),
    ("JEN-001", "Jeneratör marş aküsü zayıf", Priority.HIGH, Status.CLOSED, 16),
    ("JEN-001", "Egzoz bağlantısında gevşeme", Priority.MEDIUM, Status.CLOSED, 40),
    ("JEN-002", "Kontrol panelinde sigorta atması", Priority.HIGH, Status.CLOSED, 22),
    ("UPS-001", "Güç kaynağı bypass moduna geçti", Priority.CRITICAL, Status.CLOSED, 27),
    ("UPS-001", "Fan filtresi tıkalı", Priority.LOW, Status.CLOSED, 61),
    ("SW-001", "Yedek güç modülü arızası", Priority.HIGH, Status.CLOSED, 33),
    ("SW-002", "İki port link vermiyor", Priority.MEDIUM, Status.CLOSED, 45),
    ("OSC-001", "Kalibrasyon sapması", Priority.MEDIUM, Status.CLOSED, 52),
    ("MUL-001", "Ekran arka ışığı yanmıyor", Priority.LOW, Status.CLOSED, 70),
    ("PRES-001", "Acil durdurma butonu takılıyor", Priority.CRITICAL, Status.CLOSED, 19),
    ("PRES-001", "Basınç göstergesi okumuyor", Priority.MEDIUM, Status.CLOSED, 48),
    ("PRES-001", "Piston hareketi yavaş", Priority.MEDIUM, Status.CLOSED, 83),
    ("PRES-002", "Torç kablosu hasarlı", Priority.HIGH, Status.CLOSED, 37),
    ("PRES-002", "Güvenlik sensörü yanlış uyarı veriyor", Priority.HIGH, Status.CLOSED, 66),
    ("KONV-001", "Rulman sesi", Priority.MEDIUM, Status.CLOSED, 55),
    ("KONV-001", "Bant gerginliği ayarsız", Priority.LOW, Status.CLOSED, 88),
    ("SRV-001", "Güç kaynağı ünitesi arızası", Priority.CRITICAL, Status.CLOSED, 74),
    ("SRV-002", "Disk dizisi uyarısı", Priority.HIGH, Status.CLOSED, 29),
    ("YAZ-001", "Baskıda çizgi oluşuyor", Priority.LOW, Status.CLOSED, 79),
    ("AP-001", "Anten bağlantısı gevşek", Priority.LOW, Status.CLOSED, 58),
]

# Kapanmış olup sonradan yeniden açılan (şu an açık) kayıtlar.
REOPENED = {"Kablosuz bağlantı sürekli kopuyor", "Yedekleme işi yarıda kalıyor"}

# (cihaz, başlık, aralık, bugüne göre sonraki tarih)
PLANS = [
    ("JEN-001", "Aylık yağ ve filtre kontrolü", 30, -4),
    ("UPS-001", "Akü testi", 90, -12),
    ("PRES-001", "Hidrolik sistem bakımı", 60, -1),
    ("PRES-002", "Eksen yağlaması", 45, 0),
    ("KONV-001", "Bant ve rulman kontrolü", 30, 3),
    ("SRV-001", "Sunucu toz temizliği", 90, 6),
    ("JEN-002", "Yük altında çalışma testi", 60, 20),
    ("OSC-001", "Kalibrasyon", 90, 45),
    ("SW-001", "Yazılım güncelleme kontrolü", 90, 70),
    ("SRV-002", "Yedekten geri dönüş denemesi", 90, 30),
]


def seed_faults():
    users = {u.username: u for u in User.objects.filter(username__in=[MANAGER, *TECHNICIANS, *REPORTERS])}
    devices = {d.code: d for d in Device.objects.all()}
    now = timezone.now()

    for index, (code, title, priority, status, days_ago) in enumerate(FAULTS):
        device = devices[code]
        reporter = users[REPORTERS[index % len(REPORTERS)]]
        if Fault.objects.filter(device=device, title=title, reported_by=reporter).exists():
            continue

        manager = users[MANAGER]
        technician = users[TECHNICIANS[index % len(TECHNICIANS)] if status == Status.CLOSED else ACTIVE_TECHNICIAN]
        created = now - timedelta(days=days_ago)
        fault = Fault.objects.create(
            device=device,
            title=title,
            description=f"{title}. Kontrol edilmesi gerekiyor.",
            priority=priority,
            reported_by=reporter,
            created_at=created,
        )

        events = []

        def log(kind, actor, hours, to_status="", note="", assignee=None):
            from_status = fault.status if to_status and kind != Kind.CREATED else ""
            if to_status:
                fault.status = to_status
            events.append(
                FaultEvent(
                    fault=fault,
                    actor=actor,
                    kind=kind,
                    from_status=from_status,
                    to_status=to_status,
                    note=note,
                    assignee=assignee,
                    created_at=created + timedelta(hours=hours),
                )
            )

        def work_until(target, start_hour):
            if target in (Status.ASSIGNED, Status.IN_PROGRESS, Status.CLOSED):
                log(Kind.ASSIGNED, manager, start_hour + 2, Status.ASSIGNED, assignee=technician)
                fault.assigned_to = technician
            if target in (Status.IN_PROGRESS, Status.CLOSED):
                log(Kind.STARTED, technician, start_hour + 5, Status.IN_PROGRESS)
            if target == Status.CLOSED:
                note = "Arıza giderildi, cihaz test edildi."
                log(Kind.CLOSED, technician, start_hour + 20, Status.CLOSED, note=note)
                fault.resolution_note = note
                fault.closed_at = created + timedelta(hours=start_hour + 20)

        log(Kind.CREATED, reporter, 0, Status.OPEN)
        if title in REOPENED:
            work_until(Status.CLOSED, 0)
            log(Kind.REOPENED, manager, 30, Status.OPEN, note="Sorun tekrarladı.")
            fault.assigned_to, fault.closed_at, fault.resolution_note = None, None, ""
        else:
            work_until(status, 0)
        if index % 4 == 0:
            log(Kind.NOTE, reporter, 24, note="Sorun gün içinde birkaç kez tekrarlandı.")

        fault.save()
        FaultEvent.objects.bulk_create(events)


def seed_maintenance():
    users = {u.username: u for u in User.objects.filter(username__in=TECHNICIANS)}
    devices = {d.code: d for d in Device.objects.all()}
    today = timezone.localdate()

    for index, (code, title, interval, offset) in enumerate(PLANS):
        next_due = today + timedelta(days=offset)
        plan, created = MaintenancePlan.objects.get_or_create(
            device=devices[code],
            title=title,
            defaults={
                "interval_days": interval,
                "next_due_date": next_due,
                "created_at": timezone.now() - timedelta(days=90),
            },
        )
        if created:
            MaintenanceRecord.objects.create(
                plan=plan,
                performed_by=users[TECHNICIANS[index % len(TECHNICIANS)]],
                performed_on=next_due - timedelta(days=interval),
                note="Periyodik bakım tamamlandı.",
            )
