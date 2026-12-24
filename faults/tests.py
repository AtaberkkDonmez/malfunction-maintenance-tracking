from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from devices.models import Device

from .models import Fault, FaultEvent
from .services import create_fault

User = get_user_model()


def make_user(username, role):
    return User.objects.create_user(username=username, password="pass12345", role=role)


def make_device(code, status=Device.Status.ACTIVE):
    return Device.objects.create(code=code, name="Test cihazı", category=Device.Category.IT, location="Depo", status=status)


class CreateFaultServiceTests(TestCase):
    def setUp(self):
        self.staff = make_user("staff1", User.Role.STAFF)
        self.device = make_device("DEV-001")

    def test_create_fault_sets_open_status_and_logs_event(self):
        fault = create_fault(
            device=self.device,
            reported_by=self.staff,
            title="Elektrik kesintisi",
            description="Cihaz çalışmıyor.",
            priority=Fault.Priority.HIGH,
        )
        self.assertEqual(fault.status, Fault.Status.OPEN)
        self.assertEqual(fault.events.count(), 1)
        event = fault.events.first()
        self.assertEqual(event.kind, FaultEvent.Kind.CREATED)
        self.assertEqual(event.actor, self.staff)
        self.assertEqual(event.to_status, Fault.Status.OPEN)

    def test_cannot_report_fault_for_retired_device(self):
        retired_device = make_device("DEV-RETIRED", status=Device.Status.RETIRED)
        with self.assertRaises(ValidationError):
            create_fault(
                device=retired_device,
                reported_by=self.staff,
                title="Arıza",
                description="Açıklama",
                priority=Fault.Priority.LOW,
            )
        self.assertEqual(Fault.objects.count(), 0)


class FaultVisibilityTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager1", User.Role.MANAGER)
        self.tech1 = make_user("tech1", User.Role.TECHNICIAN)
        self.tech2 = make_user("tech2", User.Role.TECHNICIAN)
        self.staff1 = make_user("staff1", User.Role.STAFF)
        self.staff2 = make_user("staff2", User.Role.STAFF)
        self.device = make_device("DEV-001")

        self.staff1_fault = create_fault(
            device=self.device, reported_by=self.staff1, title="Staff1 arızası",
            description="x", priority=Fault.Priority.LOW,
        )
        self.staff2_fault = create_fault(
            device=self.device, reported_by=self.staff2, title="Staff2 arızası",
            description="x", priority=Fault.Priority.LOW,
        )
        self.staff2_fault.assigned_to = self.tech1
        self.staff2_fault.status = Fault.Status.ASSIGNED
        self.staff2_fault.save()

    def test_staff_sees_only_own_faults(self):
        visible = Fault.objects.visible_to(self.staff1)
        self.assertEqual(list(visible), [self.staff1_fault])

    def test_technician_sees_assigned_and_own_reported(self):
        visible = Fault.objects.visible_to(self.tech1)
        self.assertCountEqual(list(visible), [self.staff2_fault])

    def test_technician_does_not_see_unrelated_fault(self):
        visible = Fault.objects.visible_to(self.tech2)
        self.assertEqual(list(visible), [])

    def test_manager_sees_all_faults(self):
        visible = Fault.objects.visible_to(self.manager)
        self.assertCountEqual(list(visible), [self.staff1_fault, self.staff2_fault])

    def test_staff_cannot_see_others_fault_detail(self):
        self.client.login(username="staff1", password="pass12345")
        response = self.client.get(f"/arizalar/{self.staff2_fault.pk}/")
        self.assertEqual(response.status_code, 404)

    def test_staff_can_see_own_fault_detail(self):
        self.client.login(username="staff1", password="pass12345")
        response = self.client.get(f"/arizalar/{self.staff1_fault.pk}/")
        self.assertEqual(response.status_code, 200)


class FaultCreateViewTests(TestCase):
    def setUp(self):
        self.staff = make_user("staff1", User.Role.STAFF)
        self.device = make_device("DEV-001")
        self.retired_device = make_device("DEV-002", status=Device.Status.RETIRED)
        self.client.login(username="staff1", password="pass12345")

    def test_report_fault_preselects_device_from_query_param(self):
        response = self.client.get(f"/arizalar/yeni/?cihaz={self.device.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].initial.get("device"), str(self.device.pk))

    def test_report_fault_creates_open_fault(self):
        response = self.client.post(
            "/arizalar/yeni/",
            {
                "device": self.device.pk,
                "title": "Yeni arıza",
                "description": "Açıklama",
                "priority": Fault.Priority.MEDIUM,
            },
        )
        self.assertEqual(response.status_code, 302)
        fault = Fault.objects.get(title="Yeni arıza")
        self.assertEqual(fault.status, Fault.Status.OPEN)
        self.assertEqual(fault.reported_by, self.staff)

    def test_retired_device_not_selectable(self):
        response = self.client.get("/arizalar/yeni/")
        self.assertNotContains(response, "DEV-002")

    def test_posting_retired_device_id_is_rejected(self):
        response = self.client.post(
            "/arizalar/yeni/",
            {
                "device": self.retired_device.pk,
                "title": "Yeni arıza",
                "description": "Açıklama",
                "priority": Fault.Priority.MEDIUM,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Fault.objects.filter(title="Yeni arıza").exists())


class FaultConstraintTests(TestCase):
    def setUp(self):
        self.user = make_user("manager1", User.Role.MANAGER)
        self.device = make_device("DEV-001")

    def test_assigned_status_requires_assignee(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Fault.objects.create(
                    device=self.device,
                    title="Arıza",
                    description="x",
                    priority=Fault.Priority.LOW,
                    status=Fault.Status.ASSIGNED,
                    reported_by=self.user,
                    assigned_to=None,
                )

    def test_closed_status_requires_closed_at(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Fault.objects.create(
                    device=self.device,
                    title="Arıza",
                    description="x",
                    priority=Fault.Priority.LOW,
                    status=Fault.Status.CLOSED,
                    reported_by=self.user,
                    closed_at=None,
                )

    def test_open_status_cannot_have_closed_at(self):
        from django.utils import timezone

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Fault.objects.create(
                    device=self.device,
                    title="Arıza",
                    description="x",
                    priority=Fault.Priority.LOW,
                    status=Fault.Status.OPEN,
                    reported_by=self.user,
                    closed_at=timezone.now(),
                )
