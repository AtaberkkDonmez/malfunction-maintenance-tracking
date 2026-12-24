from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from devices.models import Device

from .models import Fault, FaultEvent


class InvalidTransition(Exception):
    """Arıza iş akışında geçersiz bir durum geçişi istendiğinde fırlatılır."""


def create_fault(*, device, reported_by, title, description, priority):
    if device.status == Device.Status.RETIRED:
        raise ValidationError("Kullanımdan kaldırılmış bir cihaza arıza bildirilemez.")

    with transaction.atomic():
        fault = Fault.objects.create(
            device=device,
            title=title,
            description=description,
            priority=priority,
            status=Fault.Status.OPEN,
            reported_by=reported_by,
        )
        FaultEvent.objects.create(
            fault=fault,
            actor=reported_by,
            kind=FaultEvent.Kind.CREATED,
            to_status=Fault.Status.OPEN,
        )
    return fault


def assign_fault(*, fault_id, actor, assignee):
    with transaction.atomic():
        fault = Fault.objects.select_for_update().get(pk=fault_id)

        if not actor.is_manager:
            raise PermissionDenied

        if fault.status not in (Fault.Status.OPEN, Fault.Status.ASSIGNED, Fault.Status.IN_PROGRESS):
            raise InvalidTransition("Bu arıza bu durumdan atanamaz.")
        if not assignee.is_technician or not assignee.is_active:
            raise InvalidTransition("Yalnızca aktif bir teknisyene atama yapılabilir.")
        if fault.assigned_to_id == assignee.id:
            raise InvalidTransition("Arıza zaten bu teknisyene atanmış.")

        from_status = fault.status
        fault.status = Fault.Status.ASSIGNED
        fault.assigned_to = assignee
        fault.save(update_fields=["status", "assigned_to", "updated_at"])
        FaultEvent.objects.create(
            fault=fault,
            actor=actor,
            kind=FaultEvent.Kind.ASSIGNED,
            from_status=from_status,
            to_status=Fault.Status.ASSIGNED,
            assignee=assignee,
        )
    return fault


def start_fault(*, fault_id, actor):
    with transaction.atomic():
        fault = Fault.objects.select_for_update().get(pk=fault_id)

        if fault.assigned_to_id != actor.id:
            raise PermissionDenied
        if fault.status != Fault.Status.ASSIGNED:
            raise InvalidTransition("Arıza yalnızca atanmış durumdayken başlatılabilir.")

        from_status = fault.status
        fault.status = Fault.Status.IN_PROGRESS
        fault.save(update_fields=["status", "updated_at"])
        FaultEvent.objects.create(
            fault=fault,
            actor=actor,
            kind=FaultEvent.Kind.STARTED,
            from_status=from_status,
            to_status=Fault.Status.IN_PROGRESS,
        )
    return fault


def close_fault(*, fault_id, actor, note):
    with transaction.atomic():
        fault = Fault.objects.select_for_update().get(pk=fault_id)

        is_assigned_technician = actor.is_technician and fault.assigned_to_id == actor.id
        if not (actor.is_manager or is_assigned_technician):
            raise PermissionDenied

        if fault.status == Fault.Status.CLOSED:
            raise InvalidTransition("Arıza zaten kapalı.")
        if is_assigned_technician and not actor.is_manager and fault.status != Fault.Status.IN_PROGRESS:
            raise InvalidTransition("Teknisyen yalnızca çözülüyor durumundaki arızayı kapatabilir.")
        if not note or not note.strip():
            raise InvalidTransition("Kapatmak için çözüm notu zorunludur.")

        from_status = fault.status
        fault.status = Fault.Status.CLOSED
        fault.resolution_note = note
        fault.closed_at = timezone.now()
        fault.save(update_fields=["status", "resolution_note", "closed_at", "updated_at"])
        FaultEvent.objects.create(
            fault=fault,
            actor=actor,
            kind=FaultEvent.Kind.CLOSED,
            from_status=from_status,
            to_status=Fault.Status.CLOSED,
            note=note,
        )
    return fault


def reopen_fault(*, fault_id, actor, reason):
    with transaction.atomic():
        fault = Fault.objects.select_for_update().get(pk=fault_id)

        if not actor.is_manager:
            raise PermissionDenied
        if fault.status != Fault.Status.CLOSED:
            raise InvalidTransition("Yalnızca kapalı arızalar yeniden açılabilir.")
        if not reason or not reason.strip():
            raise InvalidTransition("Yeniden açmak için gerekçe zorunludur.")

        fault.status = Fault.Status.OPEN
        fault.assigned_to = None
        fault.closed_at = None
        fault.resolution_note = ""
        fault.save(update_fields=["status", "assigned_to", "closed_at", "resolution_note", "updated_at"])
        FaultEvent.objects.create(
            fault=fault,
            actor=actor,
            kind=FaultEvent.Kind.REOPENED,
            from_status=Fault.Status.CLOSED,
            to_status=Fault.Status.OPEN,
            note=reason,
        )
    return fault


def add_note(*, fault_id, actor, note):
    with transaction.atomic():
        fault = Fault.objects.select_for_update().get(pk=fault_id)

        if not Fault.objects.visible_to(actor).filter(pk=fault.pk).exists():
            raise PermissionDenied
        if not note or not note.strip():
            raise InvalidTransition("Not boş olamaz.")

        FaultEvent.objects.create(fault=fault, actor=actor, kind=FaultEvent.Kind.NOTE, note=note)
    return fault
