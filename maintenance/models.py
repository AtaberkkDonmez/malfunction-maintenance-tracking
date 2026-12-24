from datetime import timedelta

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from devices.models import Device

DUE_SOON_DAYS = 7


class MaintenancePlanQuerySet(models.QuerySet):
    def warnable(self):
        """Uyarı üretebilen planlar: aktif ve cihazı kullanımda."""
        return self.filter(is_active=True).exclude(device__status=Device.Status.RETIRED)

    def overdue(self):
        return self.warnable().filter(next_due_date__lt=timezone.localdate())


class MaintenancePlan(models.Model):
    device = models.ForeignKey(Device, on_delete=models.PROTECT, related_name="maintenance_plans")
    title = models.CharField(max_length=150)
    interval_days = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(3650)]
    )
    next_due_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = MaintenancePlanQuerySet.as_manager()

    class Meta:
        ordering = ["next_due_date", "id"]
        constraints = [
            models.CheckConstraint(
                name="maintenance_interval_range",
                condition=Q(interval_days__gte=1, interval_days__lte=3650),
            ),
        ]

    def __str__(self):
        return f"{self.device.code} — {self.title}"

    @property
    def due_state(self):
        if self.device.status == Device.Status.RETIRED:
            return "retired"
        if not self.is_active:
            return "inactive"
        today = timezone.localdate()
        if self.next_due_date < today:
            return "overdue"
        if self.next_due_date <= today + timedelta(days=DUE_SOON_DAYS):
            return "soon"
        return "planned"


class MaintenanceRecord(models.Model):
    plan = models.ForeignKey(MaintenancePlan, on_delete=models.PROTECT, related_name="records")
    performed_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="maintenance_records"
    )
    performed_on = models.DateField()
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["-performed_on", "-id"]

    def __str__(self):
        return f"{self.plan} — {self.performed_on:%d.%m.%Y}"
