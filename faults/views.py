from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import FaultForm
from .models import Fault
from .services import create_fault


@login_required
def fault_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("durum", "")
    priority = request.GET.get("oncelik", "")
    device_id = request.GET.get("cihaz", "")

    faults = Fault.objects.visible_to(request.user).select_related("device", "reported_by", "assigned_to")
    if q:
        faults = faults.filter(
            Q(title__icontains=q) | Q(device__code__icontains=q) | Q(device__name__icontains=q)
        )
    if status:
        faults = faults.filter(status=status)
    if priority:
        faults = faults.filter(priority=priority)
    if device_id:
        faults = faults.filter(device_id=device_id)

    paginator = Paginator(faults, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    querystring = request.GET.copy()
    querystring.pop("page", None)

    return render(
        request,
        "faults/list.html",
        {
            "page_obj": page_obj,
            "q": q,
            "status": status,
            "priority": priority,
            "device_id": device_id,
            "statuses": Fault.Status.choices,
            "priorities": Fault.Priority.choices,
            "querystring": querystring.urlencode(),
        },
    )


@login_required
def fault_create(request):
    if request.method == "POST":
        form = FaultForm(request.POST)
        if form.is_valid():
            try:
                fault = create_fault(
                    device=form.cleaned_data["device"],
                    reported_by=request.user,
                    title=form.cleaned_data["title"],
                    description=form.cleaned_data["description"],
                    priority=form.cleaned_data["priority"],
                )
            except ValidationError as exc:
                form.add_error("device", exc)
            else:
                return redirect("faults:detail", pk=fault.pk)
    else:
        initial = {}
        device_id = request.GET.get("cihaz")
        if device_id:
            initial["device"] = device_id
        form = FaultForm(initial=initial)
    return render(request, "faults/form.html", {"form": form})


@login_required
def fault_detail(request, pk):
    fault = get_object_or_404(
        Fault.objects.visible_to(request.user).select_related("device", "reported_by", "assigned_to"),
        pk=pk,
    )
    events = fault.events.select_related("actor", "assignee")
    return render(request, "faults/detail.html", {"fault": fault, "events": events})
