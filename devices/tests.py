from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Device

User = get_user_model()


def make_user(username, role):
    return User.objects.create_user(username=username, password="pass12345", role=role)


class DevicePermissionTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager1", User.Role.MANAGER)
        self.technician = make_user("tech1", User.Role.TECHNICIAN)
        self.staff = make_user("staff1", User.Role.STAFF)
        self.device = Device.objects.create(
            code="DEV-001", name="Test cihazı", category=Device.Category.IT, location="Depo"
        )

    def test_manager_can_create_device(self):
        self.client.login(username="manager1", password="pass12345")
        response = self.client.post(
            "/cihazlar/yeni/",
            {
                "code": "dev-002",
                "name": "Yeni cihaz",
                "category": Device.Category.IT,
                "location": "Depo",
                "serial_number": "",
                "status": Device.Status.ACTIVE,
            },
        )
        self.assertEqual(response.status_code, 302)
        device = Device.objects.get(code="DEV-002")
        self.assertEqual(device.name, "Yeni cihaz")

    def test_manager_can_update_device(self):
        self.client.login(username="manager1", password="pass12345")
        response = self.client.post(
            f"/cihazlar/{self.device.pk}/duzenle/",
            {
                "code": self.device.code,
                "name": "Güncellenmiş ad",
                "category": Device.Category.IT,
                "location": "Depo",
                "serial_number": "",
                "status": Device.Status.ACTIVE,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.device.refresh_from_db()
        self.assertEqual(self.device.name, "Güncellenmiş ad")

    def test_technician_cannot_create_device(self):
        self.client.login(username="tech1", password="pass12345")
        response = self.client.get("/cihazlar/yeni/")
        self.assertEqual(response.status_code, 403)

    def test_staff_cannot_update_device(self):
        self.client.login(username="staff1", password="pass12345")
        response = self.client.post(f"/cihazlar/{self.device.pk}/duzenle/", {})
        self.assertEqual(response.status_code, 403)

    def test_all_roles_can_view_list_and_detail(self):
        for user in (self.manager, self.technician, self.staff):
            self.client.login(username=user.username, password="pass12345")
            self.assertEqual(self.client.get("/cihazlar/").status_code, 200)
            self.assertEqual(self.client.get(f"/cihazlar/{self.device.pk}/").status_code, 200)


class DeviceFormValidationTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager2", User.Role.MANAGER)
        Device.objects.create(code="DUP-001", name="İlk cihaz", category=Device.Category.IT, location="Depo")

    def test_duplicate_code_shows_friendly_error(self):
        self.client.login(username="manager2", password="pass12345")
        response = self.client.post(
            "/cihazlar/yeni/",
            {
                "code": "dup-001",
                "name": "İkinci cihaz",
                "category": Device.Category.IT,
                "location": "Depo",
                "serial_number": "",
                "status": Device.Status.ACTIVE,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu envanter kodu zaten kullanılıyor.")
        self.assertEqual(Device.objects.filter(code="DUP-001").count(), 1)

    def test_code_is_uppercased(self):
        self.client.login(username="manager2", password="pass12345")
        self.client.post(
            "/cihazlar/yeni/",
            {
                "code": "low-001",
                "name": "Küçük harfli kod",
                "category": Device.Category.IT,
                "location": "Depo",
                "serial_number": "",
                "status": Device.Status.ACTIVE,
            },
        )
        self.assertTrue(Device.objects.filter(code="LOW-001").exists())


class DeviceListFilterTests(TestCase):
    def setUp(self):
        self.staff = make_user("staff2", User.Role.STAFF)
        for i in range(25):
            Device.objects.create(
                code=f"FLT-{i:03d}",
                name=f"Cihaz {i}",
                category=Device.Category.IT,
                location="Depo",
                status=Device.Status.ACTIVE,
            )
        Device.objects.create(
            code="OTHER-001", name="Farklı kategori", category=Device.Category.OTHER, location="Depo"
        )
        self.client.login(username="staff2", password="pass12345")

    def test_filter_is_preserved_in_pagination_links(self):
        response = self.client.get("/cihazlar/", {"kategori": Device.Category.IT})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "kategori=IT")
        self.assertNotContains(response, "OTHER-001")

    def test_second_page_respects_filter(self):
        response = self.client.get("/cihazlar/", {"kategori": Device.Category.IT, "page": 2})
        self.assertEqual(response.status_code, 200)
        for device in response.context["page_obj"]:
            self.assertEqual(device.category, Device.Category.IT)
