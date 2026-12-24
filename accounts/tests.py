from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, TestCase

from .management.commands.seed_demo import DEMO_ACCOUNTS, EXTRA_USERS
from .permissions import manager_required, technician_required

User = get_user_model()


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
