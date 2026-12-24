import os
from datetime import timedelta
from io import StringIO
from unittest import skipUnless
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import Client, RequestFactory, TestCase
from django.utils import timezone

from devices.models import Device
from faults.models import Fault, FaultEvent
from maintenance.models import MaintenancePlan, MaintenanceRecord

from .management.commands.seed_demo import DEMO_ACCOUNTS, EXTRA_USERS
from .permissions import manager_required, technician_required

User = get_user_model()


@patch.dict(os.environ, {"DEMO_PASSWORD": "test-only-pass"})
class SeedDemoDataTests(TestCase):
    MODELS = [User, Device, Fault, FaultEvent, MaintenancePlan, MaintenanceRecord]

    def seed(self, *args):
        call_command("seed_demo", *args, stdout=StringIO())

    def counts(self):
        return [model.objects.count() for model in self.MODELS]

    def test_running_twice_does_not_duplicate(self):
        self.seed()
        first = self.counts()
        self.seed()
        self.assertEqual(self.counts(), first)
        self.assertEqual(Fault.objects.count(), 40)
        self.assertEqual(MaintenancePlan.objects.count(), 10)
        self.assertEqual(Device.objects.count(), 15)

    def test_existing_device_is_not_overwritten(self):
        Device.objects.create(
            code="JEN-001", name="Elle girilen", category=Device.Category.POWER, location="Depo"
        )
        self.seed()
        self.assertEqual(Device.objects.get(code="JEN-001").name, "Elle girilen")

    def test_history_is_consistent_with_fault_state(self):
        self.seed()
        now = timezone.now()
        for fault in Fault.objects.all():
            events = list(fault.events.all())
            self.assertEqual(events[0].kind, FaultEvent.Kind.CREATED)
            self.assertEqual([e.to_status for e in events if e.to_status][-1], fault.status)
            self.assertTrue(all(e.created_at <= now for e in events))
            self.assertGreaterEqual(events[0].created_at, now - timedelta(days=91))

    def test_maintenance_records_are_not_in_the_future(self):
        self.seed()
        self.assertFalse(MaintenanceRecord.objects.filter(performed_on__gt=timezone.localdate()).exists())

    def test_demo_accounts_are_read_only_unless_writable(self):
        self.seed()
        self.assertTrue(User.objects.get(username="demo.yonetici").is_demo)
        self.seed("--writable")
        self.assertFalse(User.objects.get(username="demo.yonetici").is_demo)

    def test_extra_users_have_no_usable_password_even_if_activated(self):
        usernames = [username for username, _ in EXTRA_USERS]
        self.seed()
        # Eski sürümün verdiği herkese açık parola, komut yeniden çalışınca kaldırılmalı.
        for user in User.objects.filter(username__in=usernames):
            user.set_password("test-only-pass")
            user.save()
        self.seed()
        User.objects.filter(username__in=usernames).update(is_active=True)
        for username in usernames:
            with self.subTest(username=username):
                self.assertFalse(User.objects.get(username=username).has_usable_password())
                self.assertFalse(self.client.login(username=username, password="test-only-pass"))

    def test_demo_accounts_can_log_in(self):
        self.seed()
        for username, _ in DEMO_ACCOUNTS:
            with self.subTest(username=username):
                self.assertTrue(self.client.login(username=username, password="test-only-pass"))

    def test_writable_is_refused_with_database_url(self):
        with patch.dict(os.environ, {"DATABASE_URL": "postgres://example.invalid/db"}):
            with self.assertRaises(CommandError):
                self.seed("--writable")

    def test_demo_user_sees_disabled_action_buttons(self):
        self.seed()
        self.client.force_login(User.objects.get(username="demo.yonetici"))
        fault = Fault.objects.filter(status=Fault.Status.OPEN).first()
        response = self.client.get(f"/arizalar/{fault.pk}/")
        self.assertContains(response, 'class="btn btn--primary" disabled>Teknisyen ata')


class LoginRedirectTests(TestCase):
    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get("/")
        self.assertRedirects(response, "/giris/?next=/", fetch_redirect_response=False)

    def test_logged_in_user_can_reach_home(self):
        User.objects.create_user(username="staff1", password="pass12345")
        self.client.login(username="staff1", password="pass12345")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)


class SidebarMenuTests(TestCase):
    def test_manager_sees_yonetim_link(self):
        User.objects.create_user(username="manager1", password="pass12345", role=User.Role.MANAGER)
        self.client.login(username="manager1", password="pass12345")
        response = self.client.get("/")
        self.assertContains(response, "Yönetim")

    def test_staff_does_not_see_yonetim_link(self):
        User.objects.create_user(username="staff2", password="pass12345", role=User.Role.STAFF)
        self.client.login(username="staff2", password="pass12345")
        response = self.client.get("/")
        self.assertNotContains(response, "Yönetim")


class DemoReadOnlyMiddlewareTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="demo.personel", password="pass12345", role=User.Role.STAFF, is_demo=True
        )
        self.client.login(username="demo.personel", password="pass12345")

    def test_demo_user_post_is_forbidden(self):
        response = self.client.post("/", {})
        self.assertEqual(response.status_code, 403)

    def test_demo_user_can_logout(self):
        response = self.client.post("/cikis/")
        self.assertRedirects(response, "/giris/")


class PermissionDecoratorTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_manager_required_allows_manager(self):
        @manager_required
        def view(request):
            return "ok"

        request = self.factory.get("/")
        request.user = User(role=User.Role.MANAGER)
        self.assertEqual(view(request), "ok")

    def test_manager_required_denies_non_manager(self):
        @manager_required
        def view(request):
            return "ok"

        request = self.factory.get("/")
        request.user = User(role=User.Role.STAFF)
        with self.assertRaises(PermissionDenied):
            view(request)

    def test_technician_required_denies_non_technician(self):
        @technician_required
        def view(request):
            return "ok"

        request = self.factory.get("/")
        request.user = User(role=User.Role.MANAGER)
        with self.assertRaises(PermissionDenied):
            view(request)


class SeedDemoCommandTests(TestCase):
    def _run(self, **options):
        from django.core.management import call_command

        call_command("seed_demo", **options)

    def test_creates_demo_and_extra_users(self):
        import os

        os.environ["DEMO_PASSWORD"] = "demo-pass-123"
        try:
            self._run()
            for username, role in DEMO_ACCOUNTS:
                user = User.objects.get(username=username)
                self.assertEqual(user.role, role)
                self.assertTrue(user.is_demo)
                self.assertFalse(user.is_staff)
                self.assertFalse(user.is_superuser)
            for username, role in EXTRA_USERS:
                user = User.objects.get(username=username)
                self.assertEqual(user.role, role)
                self.assertFalse(user.is_active)
        finally:
            del os.environ["DEMO_PASSWORD"]

    def test_is_idempotent(self):
        import os

        os.environ["DEMO_PASSWORD"] = "demo-pass-123"
        try:
            self._run()
            count_after_first = User.objects.count()
            self._run()
            self.assertEqual(User.objects.count(), count_after_first)
        finally:
            del os.environ["DEMO_PASSWORD"]

    def test_rerun_with_changed_password_updates_existing_demo_users(self):
        import os

        os.environ["DEMO_PASSWORD"] = "demo-pass-123"
        try:
            self._run()
        finally:
            del os.environ["DEMO_PASSWORD"]

        os.environ["DEMO_PASSWORD"] = "demo-pass-456"
        try:
            self._run()
            user = User.objects.get(username="demo.yonetici")
            self.assertTrue(user.check_password("demo-pass-456"))
        finally:
            del os.environ["DEMO_PASSWORD"]


@skipUnless(connection.vendor == "postgresql", "RLS yalnızca PostgreSQL'de vardır.")
class RowLevelSecurityTests(TestCase):
    def test_every_table_has_row_level_security(self):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = current_schema() AND NOT rowsecurity"
            )
            self.assertEqual([row[0] for row in cursor.fetchall()], [])


class ErrorPageTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="staff3", password="pass12345", role=User.Role.STAFF)

    def test_not_found_page_is_turkish_for_guest_and_user(self):
        self.assertContains(self.client.get("/yok/"), "Sayfa bulunamadı", status_code=404)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get("/yok/"), "Sayfa bulunamadı", status_code=404)
        self.assertContains(self.client.get("/arizalar/999999/"), "Sayfa bulunamadı", status_code=404)

    def test_forbidden_page_is_turkish(self):
        self.client.force_login(self.staff)
        self.assertContains(self.client.get("/cihazlar/yeni/"), "Bu işlem için yetkiniz yok", status_code=403)

    def test_csrf_failure_page_is_turkish_for_guest_and_user(self):
        client = Client(enforce_csrf_checks=True)
        self.assertContains(client.post("/giris/", {}), "Form gönderilemedi", status_code=403)
        client.force_login(self.staff)
        self.assertContains(client.post("/arizalar/yeni/", {}), "Form gönderilemedi", status_code=403)

    def test_server_error_page_is_turkish_and_hides_details(self):
        self.client.raise_request_exception = False
        self.client.force_login(self.staff)
        with patch("dashboard.views.render", side_effect=RuntimeError("gizli ayrıntı")):
            response = self.client.get("/")
        self.assertContains(response, "Bir sorun oluştu", status_code=500)
        self.assertNotContains(response, "gizli ayrıntı", status_code=500)
