from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from devices.models import Device

from . import services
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


class WorkflowServiceTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager10", User.Role.MANAGER)
        self.tech1 = make_user("tech10", User.Role.TECHNICIAN)
        self.tech2 = make_user("tech20", User.Role.TECHNICIAN)
        self.staff = make_user("staff10", User.Role.STAFF)
        self.device = make_device("DEV-010")
        self.fault = create_fault(
            device=self.device, reported_by=self.staff, title="Arıza",
            description="x", priority=Fault.Priority.LOW,
        )

    # assign_fault
    def test_manager_can_assign_technician(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.ASSIGNED)
        self.assertEqual(self.fault.assigned_to, self.tech1)
        event = self.fault.events.latest("id")
        self.assertEqual(event.kind, FaultEvent.Kind.ASSIGNED)
        self.assertEqual(event.assignee, self.tech1)

    def test_non_manager_cannot_assign(self):
        with self.assertRaises(PermissionDenied):
            services.assign_fault(fault_id=self.fault.pk, actor=self.staff, assignee=self.tech1)

    def test_cannot_assign_to_staff(self):
        with self.assertRaises(services.InvalidTransition):
            services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.staff)

    def test_cannot_reassign_to_same_technician(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        with self.assertRaises(services.InvalidTransition):
            services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)

    def test_cannot_assign_closed_fault(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="kapat")
        with self.assertRaises(services.InvalidTransition):
            services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech2)

    # start_fault
    def test_assigned_technician_can_start(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        services.start_fault(fault_id=self.fault.pk, actor=self.tech1)
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.IN_PROGRESS)

    def test_other_technician_cannot_start(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        with self.assertRaises(PermissionDenied):
            services.start_fault(fault_id=self.fault.pk, actor=self.tech2)

    def test_cannot_start_unassigned_fault(self):
        with self.assertRaises(PermissionDenied):
            services.start_fault(fault_id=self.fault.pk, actor=self.tech1)

    # close_fault
    def test_assigned_technician_can_close_in_progress(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        services.start_fault(fault_id=self.fault.pk, actor=self.tech1)
        services.close_fault(fault_id=self.fault.pk, actor=self.tech1, note="Çözüldü")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.CLOSED)
        self.assertIsNotNone(self.fault.closed_at)
        self.assertEqual(self.fault.resolution_note, "Çözüldü")

    def test_technician_cannot_close_without_note(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        services.start_fault(fault_id=self.fault.pk, actor=self.tech1)
        with self.assertRaises(services.InvalidTransition):
            services.close_fault(fault_id=self.fault.pk, actor=self.tech1, note="   ")

    def test_technician_cannot_close_before_starting(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        with self.assertRaises(services.InvalidTransition):
            services.close_fault(fault_id=self.fault.pk, actor=self.tech1, note="not")

    def test_manager_can_close_from_open(self):
        services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="Mükerrer kayıt")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.CLOSED)

    def test_cannot_close_already_closed(self):
        services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="not")
        with self.assertRaises(services.InvalidTransition):
            services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="tekrar")

    def test_unrelated_user_cannot_close(self):
        with self.assertRaises(PermissionDenied):
            services.close_fault(fault_id=self.fault.pk, actor=self.tech2, note="not")

    # reopen_fault
    def test_manager_can_reopen_closed_fault(self):
        services.assign_fault(fault_id=self.fault.pk, actor=self.manager, assignee=self.tech1)
        services.start_fault(fault_id=self.fault.pk, actor=self.tech1)
        services.close_fault(fault_id=self.fault.pk, actor=self.tech1, note="Çözüldü")
        services.reopen_fault(fault_id=self.fault.pk, actor=self.manager, reason="Tekrar bozuldu")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.OPEN)
        self.assertIsNone(self.fault.assigned_to)
        self.assertIsNone(self.fault.closed_at)
        self.assertEqual(self.fault.resolution_note, "")
        close_event = self.fault.events.filter(kind=FaultEvent.Kind.CLOSED).get()
        self.assertEqual(close_event.note, "Çözüldü")

    def test_reopen_requires_reason(self):
        services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="not")
        with self.assertRaises(services.InvalidTransition):
            services.reopen_fault(fault_id=self.fault.pk, actor=self.manager, reason="")

    def test_cannot_reopen_non_closed_fault(self):
        with self.assertRaises(services.InvalidTransition):
            services.reopen_fault(fault_id=self.fault.pk, actor=self.manager, reason="gerekçe")

    def test_non_manager_cannot_reopen(self):
        services.close_fault(fault_id=self.fault.pk, actor=self.manager, note="not")
        with self.assertRaises(PermissionDenied):
            services.reopen_fault(fault_id=self.fault.pk, actor=self.staff, reason="gerekçe")

    # add_note
    def test_visible_user_can_add_note(self):
        services.add_note(fault_id=self.fault.pk, actor=self.staff, note="Ek bilgi")
        note_event = self.fault.events.filter(kind=FaultEvent.Kind.NOTE).get()
        self.assertEqual(note_event.note, "Ek bilgi")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.OPEN)

    def test_invisible_user_cannot_add_note(self):
        with self.assertRaises(PermissionDenied):
            services.add_note(fault_id=self.fault.pk, actor=self.tech2, note="Not")

    def test_empty_note_rejected(self):
        with self.assertRaises(services.InvalidTransition):
            services.add_note(fault_id=self.fault.pk, actor=self.staff, note="   ")


class WorkflowViewTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager11", User.Role.MANAGER)
        self.tech1 = make_user("tech11", User.Role.TECHNICIAN)
        self.staff = make_user("staff11", User.Role.STAFF)
        self.device = make_device("DEV-011")
        self.fault = create_fault(
            device=self.device, reported_by=self.staff, title="Arıza",
            description="x", priority=Fault.Priority.LOW,
        )

    def test_full_workflow_end_to_end(self):
        self.client.login(username="manager11", password="pass12345")
        resp = self.client.post(f"/arizalar/{self.fault.pk}/ata/", {"assignee": self.tech1.pk})
        self.assertRedirects(resp, f"/arizalar/{self.fault.pk}/")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.ASSIGNED)
        self.client.logout()

        self.client.login(username="tech11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/baslat/")
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.IN_PROGRESS)

        self.client.post(f"/arizalar/{self.fault.pk}/kapat/", {"note": "Çözüldü"})
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.CLOSED)
        self.client.logout()

        self.client.login(username="manager11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/yeniden-ac/", {"reason": "Tekrar bozuldu"})
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.OPEN)

    def test_invalid_transition_shows_turkish_message_and_leaves_fault_unchanged(self):
        self.client.login(username="manager11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/ata/", {"assignee": self.tech1.pk})
        self.client.logout()

        self.client.login(username="tech11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/baslat/")
        response = self.client.post(f"/arizalar/{self.fault.pk}/baslat/", follow=True)
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.IN_PROGRESS)
        messages = [str(m) for m in response.context["messages"]]
        self.assertTrue(any("başlatılabilir" in m for m in messages))

    def test_close_without_note_is_rejected(self):
        self.client.login(username="manager11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/ata/", {"assignee": self.tech1.pk})
        self.client.logout()
        self.client.login(username="tech11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/baslat/")
        response = self.client.post(f"/arizalar/{self.fault.pk}/kapat/", {"note": ""}, follow=True)
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.IN_PROGRESS)
        messages = [str(m) for m in response.context["messages"]]
        self.assertTrue(any("zorunlu" in m for m in messages))

    def test_reopen_without_reason_is_rejected(self):
        self.client.login(username="manager11", password="pass12345")
        self.client.post(f"/arizalar/{self.fault.pk}/kapat/", {"note": "not"})
        response = self.client.post(f"/arizalar/{self.fault.pk}/yeniden-ac/", {"reason": ""}, follow=True)
        self.fault.refresh_from_db()
        self.assertEqual(self.fault.status, Fault.Status.CLOSED)
        messages = [str(m) for m in response.context["messages"]]
        self.assertTrue(any("zorunlu" in m for m in messages))


class FaultListFilterTests(TestCase):
    def setUp(self):
        self.manager = make_user("manager12", User.Role.MANAGER)
        self.device = make_device("DEV-012")
        self.fault = create_fault(
            device=self.device, reported_by=self.manager, title="Arıza",
            description="x", priority=Fault.Priority.LOW,
        )
        self.client.force_login(self.manager)

    def test_device_filter_accepts_valid_id(self):
        response = self.client.get("/arizalar/", {"cihaz": self.device.pk})
        self.assertEqual(list(response.context["page_obj"]), [self.fault])

    def test_invalid_device_filter_returns_empty_list(self):
        for value in ("abc", "-1", "1.5", "²", "9" * 25, "9" * 5000):
            with self.subTest(value=value[:30]):
                response = self.client.get("/arizalar/", {"cihaz": value})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(response.context["page_obj"]), [])


class TypedTextPreservedTests(TestCase):
    NOTE = "Sigorta <değişti>"
    NOTE_HTML = "Sigorta &lt;değişti&gt;"

    def setUp(self):
        self.manager = make_user("manager13", User.Role.MANAGER)
        self.tech1 = make_user("tech13", User.Role.TECHNICIAN)
        self.tech2 = make_user("tech14", User.Role.TECHNICIAN)
        self.device = make_device("DEV-013")

    def started_fault(self, reported_by):
        fault = create_fault(
            device=self.device, reported_by=reported_by, title="Gizli başlık",
            description="x", priority=Fault.Priority.LOW,
        )
        services.assign_fault(fault_id=fault.pk, actor=self.manager, assignee=self.tech1)
        services.start_fault(fault_id=fault.pk, actor=self.tech1)
        return fault

    def close(self, pk):
        self.client.force_login(self.tech1)
        return self.client.post(f"/arizalar/{pk}/kapat/", {"note": self.NOTE})

    def test_note_is_kept_when_fault_was_already_closed(self):
        fault = self.started_fault(self.manager)
        services.close_fault(fault_id=fault.pk, actor=self.manager, note="Yönetici notu")
        response = self.close(fault.pk)
        self.assertContains(response, self.NOTE_HTML)
        self.assertContains(response, "Arıza zaten kapalı.")
        fault.refresh_from_db()
        self.assertEqual(fault.resolution_note, "Yönetici notu")

    def test_note_is_kept_when_reassigned_fault_is_no_longer_visible(self):
        fault = self.started_fault(self.manager)
        services.assign_fault(fault_id=fault.pk, actor=self.manager, assignee=self.tech2)
        response = self.close(fault.pk)
        self.assertContains(response, self.NOTE_HTML, status_code=404)
        self.assertNotContains(response, "Gizli başlık", status_code=404)
        fault.refresh_from_db()
        self.assertEqual(fault.status, Fault.Status.ASSIGNED)

    def test_note_is_kept_when_reassigned_fault_is_still_visible(self):
        fault = self.started_fault(self.tech1)
        services.assign_fault(fault_id=fault.pk, actor=self.manager, assignee=self.tech2)
        self.assertContains(self.close(fault.pk), self.NOTE_HTML, status_code=403)

    def test_hidden_and_missing_faults_get_the_same_answer(self):
        fault = self.started_fault(self.manager)
        services.assign_fault(fault_id=fault.pk, actor=self.manager, assignee=self.tech2)
        hidden, missing = self.close(fault.pk), self.close(999999)
        self.assertEqual(hidden.status_code, missing.status_code)
        self.assertEqual(hidden.context["text"], missing.context["text"])
        self.assertEqual(hidden.templates[0].name, missing.templates[0].name)

    def test_reopen_reason_is_kept_when_fault_was_already_reopened(self):
        fault = self.started_fault(self.manager)
        services.close_fault(fault_id=fault.pk, actor=self.manager, note="Çözüldü")
        services.reopen_fault(fault_id=fault.pk, actor=self.manager, reason="İlk gerekçe")
        self.client.force_login(self.manager)
        response = self.client.post(f"/arizalar/{fault.pk}/yeniden-ac/", {"reason": self.NOTE})
        self.assertContains(response, self.NOTE_HTML)
        self.assertContains(response, "Yalnızca kapalı arızalar yeniden açılabilir.")
        self.assertEqual(fault.events.filter(kind=FaultEvent.Kind.REOPENED).count(), 1)

    def test_added_note_is_kept_when_reassigned_fault_is_no_longer_visible(self):
        fault = self.started_fault(self.manager)
        services.assign_fault(fault_id=fault.pk, actor=self.manager, assignee=self.tech2)
        self.client.force_login(self.tech1)
        response = self.client.post(f"/arizalar/{fault.pk}/not-ekle/", {"note": self.NOTE})
        self.assertContains(response, self.NOTE_HTML, status_code=404)
        self.assertNotContains(response, "Gizli başlık", status_code=404)
        self.assertFalse(fault.events.filter(kind=FaultEvent.Kind.NOTE).exists())
