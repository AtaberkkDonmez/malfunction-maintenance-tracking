from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import manager_required
from faults.models import Fault
from maintenance.models import MaintenanceRecord

from .forms import DeviceForm
from .models import Device


@login_required
def device_list(request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("kategori", "")
    status = request.GET.get("durum", "")

    devices = Device.objects.all()
    if q:
        devices = devices.filter(Q(code__icontains=q) | Q(name__icontains=q) | Q(location__icontains=q))
    if category:
        devices = devices.filter(category=category)
    if status:
        devices = devices.filter(status=status)

    paginator = Paginator(devices, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    querystring = request.GET.copy()
    querystring.pop("page", None)

    return render(
        request,
        "devices/list.html",
        {
            "page_obj": page_obj,
            "q": q,
            "category": category,
            "status": status,
            "categories": Device.Category.choices,
            "statuses": Device.Status.choices,
            "querystring": querystring.urlencode(),
        },
    )


@login_required
def device_detail(request, pk):
    device = get_object_or_404(Device, pk=pk)
    faults = (
        Fault.objects.visible_to(request.user)
        .filter(device=device)
        .select_related("reported_by", "assigned_to")
    )
    plans = device.maintenance_plans.select_related("device")
    records = MaintenanceRecord.objects.filter(plan__device=device).select_related("plan", "performed_by")
    return render(
        request,
        "devices/detail.html",
        {"device": device, "faults": faults, "plans": plans, "records": records},
    )


@login_required
@manager_required
def device_create(request):
    if request.method == "POST":
        form = DeviceForm(request.POST)
        if form.is_valid():
            device = form.save()
            return redirect("devices:detail", pk=device.pk)
    else:
        form = DeviceForm()
    return render(request, "devices/form.html", {"form": form, "is_new": True})


@login_required
@manager_required
def device_update(request, pk):
    device = get_object_or_404(Device, pk=pk)
    if request.method == "POST":
        form = DeviceForm(request.POST, instance=device)
        if form.is_valid():
            form.save()
            return redirect("devices:detail", pk=device.pk)
    else:
        form = DeviceForm(instance=device)
    return render(request, "devices/form.html", {"form": form, "is_new": False, "device": device})
