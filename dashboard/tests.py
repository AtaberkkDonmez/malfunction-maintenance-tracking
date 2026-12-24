from django.contrib.auth import get_user_model
from django.test import TestCase

from devices.models import Device
from faults.models import Fault
from faults.services import assign_fault, close_fault, create_fault

User = get_user_model()


def make_user(username, role):
    return User.objects.create_user(username=username, password="pass12345", role=role)


def make_device(code, status=Device.Status.ACTIVE):
    return Device.objects.create(
        code=code, name="Test cihazı", category=Device.Category.IT, location="Depo", status=status
    )


class DashboardEmptyStateTests(TestCase):
    def test_dashboard_renders_with_no_records(self):
        make_user("staff1", User.Role.STAFF)
        self.client.login(username="staff1", password="pass12345")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kapanmamış kritik arıza yok.")
        self.assertContains(response, "Henüz arıza kaydı yok.")
        self.assertContains(response, "Henüz işlem yok.")


class DashboardStatusCountTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager1", User.Role.MANAGER)
        self.staff = make_user("staff1", User.Role.STAFF)
        self.device = make_device("DEV-001")
        self.open_fault = create_fault(
            device=self.device, reported_by=self.staff, title="Açık arıza",
            description="x", priority=Fault.Priority.LOW,
        )
        self.closed_fault = create_fault(
            device=self.device, reported_by=self.staff, title="Kapalı arıza",
            description="x", priority=Fault.Priority.LOW,
        )
        close_fault(fault_id=self.closed_fault.pk, actor=self.manager, note="Çözüldü")

    def test_status_counts_match_filtered_list_counts(self):
        self.client.login(username="manager1", password="pass12345")
        response = self.client.get("/")
        status_counts = {item["value"]: item["count"] for item in response.context["status_counts"]}
        self.assertEqual(status_counts[Fault.Status.OPEN], 1)
        self.assertEqual(status_counts[Fault.Status.CLOSED], 1)

        list_response = self.client.get("/arizalar/?durum=OPEN")
        self.assertEqual(list_response.context["page_obj"].paginator.count, status_counts[Fault.Status.OPEN])

        list_response = self.client.get("/arizalar/?durum=CLOSED")
        self.assertEqual(list_response.context["page_obj"].paginator.count, status_counts[Fault.Status.CLOSED])


class DashboardVisibilityTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager2", User.Role.MANAGER)
        self.staff1 = make_user("staff2", User.Role.STAFF)
        self.staff2 = make_user("staff3", User.Role.STAFF)
        self.device = make_device("DEV-002")
        self.staff1_fault = create_fault(
            device=self.device, reported_by=self.staff1, title="Staff2 arızası",
            description="x", priority=Fault.Priority.CRITICAL,
        )
        self.staff2_fault = create_fault(
            device=self.device, reported_by=self.staff2, title="Staff3 arızası",
            description="x", priority=Fault.Priority.CRITICAL,
        )

    def test_staff_dashboard_excludes_other_staff_faults(self):
        self.client.login(username="staff2", password="pass12345")
        response = self.client.get("/")
        status_counts = {item["value"]: item["count"] for item in response.context["status_counts"]}
        self.assertEqual(status_counts[Fault.Status.OPEN], 1)

        open_critical_ids = [f.pk for f in response.context["open_critical_faults"]]
        self.assertEqual(open_critical_ids, [self.staff1_fault.pk])

        device_counts = {d["device_id"]: d["fault_count"] for d in response.context["top_devices"]}
        self.assertEqual(device_counts[self.device.pk], 1)

        self.assertNotContains(response, "Staff3 arızası")

    def test_manager_dashboard_sees_all_faults(self):
        self.client.login(username="manager2", password="pass12345")
        response = self.client.get("/")
        status_counts = {item["value"]: item["count"] for item in response.context["status_counts"]}
        self.assertEqual(status_counts[Fault.Status.OPEN], 2)

        device_counts = {d["device_id"]: d["fault_count"] for d in response.context["top_devices"]}
        self.assertEqual(device_counts[self.device.pk], 2)


class DashboardRecentEventsTests(TestCase):
    def test_recent_events_limited_to_visible_faults(self):
        manager = make_user("manager3", User.Role.MANAGER)
        tech = make_user("tech3", User.Role.TECHNICIAN)
        staff1 = make_user("staff4", User.Role.STAFF)
        staff2 = make_user("staff5", User.Role.STAFF)
        device = make_device("DEV-003")

        staff1_fault = create_fault(
            device=device, reported_by=staff1, title="Staff4 arızası",
            description="x", priority=Fault.Priority.LOW,
        )
        create_fault(
            device=device, reported_by=staff2, title="Staff5 arızası",
            description="x", priority=Fault.Priority.LOW,
        )
        assign_fault(fault_id=staff1_fault.pk, actor=manager, assignee=tech)

        self.client.login(username="staff4", password="pass12345")
        response = self.client.get("/")
        event_fault_ids = {event.fault_id for event in response.context["recent_events"]}
        self.assertEqual(event_fault_ids, {staff1_fault.pk})
