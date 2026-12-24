from django.core.exceptions import ValidationError
from django.db import transaction

from devices.models import Device

from .models import Fault, FaultEvent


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
