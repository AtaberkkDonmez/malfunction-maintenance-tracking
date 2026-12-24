from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from devices.models import Device

from .models import MaintenancePlan, MaintenanceRecord


def complete_maintenance(*, plan_id, actor, performed_on, note=""):
    if not (actor.is_manager or actor.is_technician):
        raise PermissionDenied

    with transaction.atomic():
        plan = MaintenancePlan.objects.select_for_update().get(pk=plan_id)

        if not plan.is_active or plan.device.status == Device.Status.RETIRED:
            raise ValidationError("Bu plana bakım kaydı eklenemez.")
        if performed_on > timezone.localdate():
            raise ValidationError("Gelecek tarihli bakım kaydı girilemez.")
        # Plan kilitli olduğu için aynı anda gelen iki istek bu denetimi birlikte geçemez.
        if plan.records.filter(performed_on=performed_on).exists():
            raise ValidationError("Bu planın bu tarihli bakımı zaten kaydedilmiş.")

        record = MaintenanceRecord.objects.create(
            plan=plan, performed_by=actor, performed_on=performed_on, note=note
        )
        plan.next_due_date = performed_on + timedelta(days=plan.interval_days)
        plan.save(update_fields=["next_due_date"])
    return record
