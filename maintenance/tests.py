from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.utils import timezone

from devices.models import Device

from .models import MaintenancePlan, MaintenanceRecord
from .services import complete_maintenance

User = get_user_model()


def make_user(username, role, **extra):
    return User.objects.create_user(username=username, password="pass12345", role=role, **extra)


def make_device(code, status=Device.Status.ACTIVE):
    return Device.objects.create(
        code=code, name="Test cihazı", category=Device.Category.IT, location="Depo", status=status
    )


def make_plan(device, days_from_today=0, **extra):
    return MaintenancePlan.objects.create(
        device=device,
        title=extra.pop("title", "Genel bakım"),
        interval_days=30,
        next_due_date=timezone.localdate() + timedelta(days=days_from_today),
        **extra,
    )


class DueStateTests(TestCase):
    def setUp(self):
        self.device = make_device("M-001")

    def test_due_state_boundaries(self):
        for offset, expected in [(-1, "overdue"), (0, "soon"), (7, "soon"), (8, "planned")]:
            with self.subTest(offset=offset):
                self.assertEqual(make_plan(self.device, offset).due_state, expected)

    def test_retired_and_inactive_plans_do_not_warn(self):
        retired = make_plan(make_device("M-002", Device.Status.RETIRED), -5)
        inactive = make_plan(self.device, -5, is_active=False)
        self.assertEqual(retired.due_state, "retired")
        self.assertEqual(inactive.due_state, "inactive")
        self.assertEqual(list(MaintenancePlan.objects.overdue()), [])


class CompleteMaintenanceTests(TestCase):
    def setUp(self):
        self.tech = make_user("tech", User.Role.TECHNICIAN)
        self.staff = make_user("staff", User.Role.STAFF)
        self.plan = make_plan(make_device("M-001"), -3)
        self.today = timezone.localdate()

    def complete(self, actor=None, performed_on=None):
        return complete_maintenance(
            plan_id=self.plan.pk, actor=actor or self.tech, performed_on=performed_on or self.today
        )

    def assert_unchanged(self):
        self.assertFalse(MaintenanceRecord.objects.exists())
        self.plan.refresh_from_db()
        self.assertEqual(self.plan.next_due_date, self.today - timedelta(days=3))

    def test_creates_record_and_moves_next_date(self):
        performed_on = self.today - timedelta(days=2)
        record = self.complete(performed_on=performed_on)
        self.plan.refresh_from_db()
        self.assertEqual(record.performed_by, self.tech)
        self.assertEqual(self.plan.next_due_date, performed_on + timedelta(days=30))

    def test_record_is_rolled_back_when_date_update_fails(self):
        with patch.object(MaintenancePlan, "save", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.complete()
        self.assert_unchanged()

    def test_future_date_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.complete(performed_on=self.today + timedelta(days=1))
        self.assert_unchanged()

    def test_staff_cannot_complete(self):
        with self.assertRaises(PermissionDenied):
            self.complete(actor=self.staff)
        self.assert_unchanged()

    def test_same_day_record_is_rejected(self):
        self.complete()
        with self.assertRaises(ValidationError):
            self.complete()
        self.assertEqual(MaintenanceRecord.objects.count(), 1)

    def test_same_day_record_is_allowed_for_another_plan(self):
        self.complete()
        other = make_plan(self.plan.device, title="Diğer iş")
        complete_maintenance(plan_id=other.pk, actor=self.tech, performed_on=self.today)
        self.assertEqual(MaintenanceRecord.objects.count(), 2)

    def test_retired_device_is_rejected(self):
        Device.objects.filter(pk=self.plan.device_id).update(status=Device.Status.RETIRED)
        with self.assertRaises(ValidationError):
            self.complete()
        self.assert_unchanged()


class MaintenanceViewTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager", User.Role.MANAGER)
        self.tech = make_user("tech", User.Role.TECHNICIAN)
        self.staff = make_user("staff", User.Role.STAFF)
        self.device = make_device("M-001")
        self.plan = make_plan(self.device, -1, title="Gecikmiş iş")

    def test_only_manager_can_create_or_edit_plan(self):
        for user in (self.tech, self.staff):
            self.client.force_login(user)
            self.assertEqual(self.client.get("/bakim/yeni/").status_code, 403)
            self.assertEqual(self.client.get(f"/bakim/{self.plan.pk}/duzenle/").status_code, 403)

    def test_manager_creates_plan(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            "/bakim/yeni/",
            {
                "device": self.device.pk,
                "title": "Yeni plan",
                "interval_days": 90,
                "next_due_date": "2030-01-15",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, "/bakim/")
        self.assertTrue(MaintenancePlan.objects.filter(title="Yeni plan").exists())

    def test_interval_outside_range_is_rejected(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            "/bakim/yeni/",
            {"device": self.device.pk, "title": "x", "interval_days": 3651, "next_due_date": "2030-01-15"},
        )
        self.assertIn("interval_days", response.context["form"].errors)

    def edit_plan(self, **data):
        """Düzenleme sayfası açıldıktan sonra bakım kaydedilmiş gibi formu gönderir."""
        self.client.force_login(self.manager)
        page = self.client.get(f"/bakim/{self.plan.pk}/duzenle/")
        opened_date = self.plan.next_due_date.isoformat()
        self.assertContains(page, 'name="initial-next_due_date"')
        complete_maintenance(plan_id=self.plan.pk, actor=self.tech, performed_on=timezone.localdate())
        response = self.client.post(
            f"/bakim/{self.plan.pk}/duzenle/",
            {
                "device": self.device.pk,
                "title": "Yeni başlık",
                "interval_days": 30,
                "next_due_date": opened_date,
                "initial-next_due_date": opened_date,
                "is_active": "on",
                **data,
            },
        )
        self.plan.refresh_from_db()
        return response

    def test_stale_edit_keeps_date_set_by_maintenance(self):
        self.assertRedirects(self.edit_plan(), "/bakim/")
        self.assertEqual(self.plan.title, "Yeni başlık")
        self.assertEqual(self.plan.next_due_date, timezone.localdate() + timedelta(days=30))

    def test_date_changed_by_manager_is_saved(self):
        self.edit_plan(next_due_date="2030-01-15")
        self.assertEqual(self.plan.next_due_date.isoformat(), "2030-01-15")

    def test_stale_date_is_still_ignored_after_form_error(self):
        opened_date = self.plan.next_due_date.isoformat()
        response = self.edit_plan(title="")
        self.assertIn("title", response.context["form"].errors)
        self.assertInHTML(
            f'<input type="hidden" name="initial-next_due_date" value="{opened_date}"'
            ' id="initial-id_next_due_date">',
            response.content.decode(),
        )

    def test_second_submission_shows_form_error(self):
        self.client.force_login(self.tech)
        data = {"performed_on": timezone.localdate().isoformat(), "note": "Filtre değişti"}
        self.client.post(f"/bakim/{self.plan.pk}/tamamla/", data)
        response = self.client.post(f"/bakim/{self.plan.pk}/tamamla/", data)
        self.assertContains(response, "zaten kaydedilmiş")
        self.assertEqual(MaintenanceRecord.objects.count(), 1)

    def test_technician_records_maintenance_and_history_is_shown(self):
        self.client.force_login(self.tech)
        response = self.client.post(
            f"/bakim/{self.plan.pk}/tamamla/",
            {"performed_on": timezone.localdate().isoformat(), "note": "Filtre değişti"},
        )
        self.assertRedirects(response, f"/cihazlar/{self.device.pk}/")
        self.assertContains(self.client.get(f"/cihazlar/{self.device.pk}/"), "Filtre değişti")

    def test_future_date_shows_form_error(self):
        self.client.force_login(self.tech)
        tomorrow = timezone.localdate() + timedelta(days=1)
        response = self.client.post(f"/bakim/{self.plan.pk}/tamamla/", {"performed_on": tomorrow.isoformat()})
        self.assertContains(response, "Gelecek tarihli")

    def test_staff_and_demo_users_cannot_record(self):
        demo = make_user("demo", User.Role.TECHNICIAN, is_demo=True)
        for user in (self.staff, demo):
            self.client.force_login(user)
            response = self.client.post(
                f"/bakim/{self.plan.pk}/tamamla/", {"performed_on": timezone.localdate().isoformat()}
            )
            self.assertEqual(response.status_code, 403)
        self.assertFalse(MaintenanceRecord.objects.exists())

    def test_list_puts_overdue_first_and_retired_last(self):
        planned = make_plan(self.device, 30)
        retired = make_plan(make_device("M-002", Device.Status.RETIRED), -100)
        self.client.force_login(self.staff)
        response = self.client.get("/bakim/")
        self.assertEqual(list(response.context["page_obj"]), [self.plan, planned, retired])

    def test_dashboard_shows_only_warnable_overdue_plans(self):
        make_plan(make_device("M-002", Device.Status.RETIRED), -100, title="Emekli cihaz planı")
        self.client.force_login(self.staff)
        response = self.client.get("/")
        self.assertEqual(list(response.context["overdue_plans"]), [self.plan])
        self.assertNotContains(response, "Emekli cihaz planı")
