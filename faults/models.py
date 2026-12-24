from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from devices.models import Device


class FaultQuerySet(models.QuerySet):
    def visible_to(self, user):
        if user.is_manager:
            return self
        if user.is_technician:
            return self.filter(Q(assigned_to=user) | Q(reported_by=user))
        return self.filter(reported_by=user)


class Fault(models.Model):
    class Priority(models.TextChoices):
        LOW = "LOW", "Düşük"
        MEDIUM = "MEDIUM", "Orta"
        HIGH = "HIGH", "Yüksek"
        CRITICAL = "CRITICAL", "Kritik"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Açık"
        ASSIGNED = "ASSIGNED", "Atandı"
        IN_PROGRESS = "IN_PROGRESS", "Çözülüyor"
        CLOSED = "CLOSED", "Kapandı"

    device = models.ForeignKey(Device, on_delete=models.PROTECT, related_name="faults")
    title = models.CharField(max_length=150)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=Priority.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    reported_by = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="reported_faults"
    )
    assigned_to = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="assigned_faults", null=True, blank=True
    )
    resolution_note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    objects = FaultQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                name="fault_assignee_required",
                condition=~Q(status__in=["ASSIGNED", "IN_PROGRESS"]) | Q(assigned_to__isnull=False),
            ),
            models.CheckConstraint(
                name="fault_closed_at_matches_status",
                condition=Q(status="CLOSED", closed_at__isnull=False)
                | (~Q(status="CLOSED") & Q(closed_at__isnull=True)),
            ),
        ]

    def __str__(self):
        return f"{self.code} — {self.title}"

    @property
    def code(self):
        return f"ARZ-{self.id:04d}"

    def get_absolute_url(self):
        return reverse("faults:detail", args=[self.pk])


class FaultEvent(models.Model):
    class Kind(models.TextChoices):
        CREATED = "CREATED", "Oluşturuldu"
        ASSIGNED = "ASSIGNED", "Atandı"
        STARTED = "STARTED", "Başlatıldı"
        CLOSED = "CLOSED", "Kapatıldı"
        REOPENED = "REOPENED", "Yeniden açıldı"
        NOTE = "NOTE", "Not"

    fault = models.ForeignKey(Fault, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="fault_events")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    from_status = models.CharField(max_length=20, blank=True)
    to_status = models.CharField(max_length=20, blank=True)
    assignee = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="fault_assignments", null=True, blank=True
    )
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.fault.code} — {self.get_kind_display()}"
