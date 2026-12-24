from django.db.models import Count

from faults.models import Fault, FaultEvent
from maintenance.models import MaintenancePlan

RECENT_EVENTS_LIMIT = 10
TOP_DEVICES_LIMIT = 5


def build_dashboard_data(user):
    faults = Fault.objects.visible_to(user)

    status_counts = [
        {"value": value, "label": label, "count": faults.filter(status=value).count()}
        for value, label in Fault.Status.choices
    ]

    open_critical_faults = (
        faults.filter(priority=Fault.Priority.CRITICAL)
        .exclude(status=Fault.Status.CLOSED)
        .select_related("device")
    )

    top_devices = list(
        faults.values("device_id", "device__code", "device__name")
        .annotate(fault_count=Count("id"))
        .order_by("-fault_count", "device__code")[:TOP_DEVICES_LIMIT]
    )
    max_device_fault_count = max((d["fault_count"] for d in top_devices), default=0)

    recent_events = (
        FaultEvent.objects.filter(fault__in=faults)
        .select_related("fault", "fault__device", "actor")
        .order_by("-created_at", "-id")[:RECENT_EVENTS_LIMIT]
    )

    return {
        "status_counts": status_counts,
        "open_critical_faults": open_critical_faults,
        "top_devices": top_devices,
        "max_device_fault_count": max_device_fault_count,
        "recent_events": recent_events,
        "overdue_plans": MaintenancePlan.objects.overdue().select_related("device"),
    }
