from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import manager_required
from devices.models import Device

from . import services
from .forms import CompleteMaintenanceForm, MaintenancePlanForm
from .models import MaintenancePlan


@login_required
def plan_list(request):
    # Uyarı üretmeyen planlar (pasif, kullanımdan kaldırılmış cihaz) sona gider.
    plans = (
        MaintenancePlan.objects.select_related("device")
        .annotate(
            muted=Case(
                When(Q(is_active=False) | Q(device__status=Device.Status.RETIRED), then=Value(1)),
                default=Value(0),
                output_field=IntegerField(),
            )
        )
        .order_by("muted", "next_due_date", "id")
    )
    page_obj = Paginator(plans, 20).get_page(request.GET.get("page"))
    return render(request, "maintenance/list.html", {"page_obj": page_obj})


@login_required
@manager_required
def plan_create(request):
    if request.method == "POST":
        form = MaintenancePlanForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("maintenance:list")
    else:
        form = MaintenancePlanForm(initial={"device": request.GET.get("cihaz")})
    return render(request, "maintenance/form.html", {"form": form, "title": "Bakım planı ekle"})


@login_required
@manager_required
def plan_update(request, pk):
    plan = get_object_or_404(MaintenancePlan, pk=pk)
    if request.method == "POST":
        form = MaintenancePlanForm(request.POST, instance=plan)
        if form.is_valid():
            # Yalnızca değişen alanlar yazılır. Yoksa sayfa açıkken kaydedilen bakımın
            # ilerlettiği tarih, formdaki eski tarihle ezilir.
            form.save(commit=False).save(update_fields=form.changed_data)
            return redirect("maintenance:list")
    else:
        form = MaintenancePlanForm(instance=plan)
    return render(request, "maintenance/form.html", {"form": form, "title": "Bakım planını düzenle"})


@login_required
def plan_complete(request, pk):
    if not (request.user.is_manager or request.user.is_technician):
        raise PermissionDenied
    plan = get_object_or_404(MaintenancePlan.objects.select_related("device"), pk=pk)
    if request.method == "POST":
        form = CompleteMaintenanceForm(request.POST)
        if form.is_valid():
            try:
                services.complete_maintenance(plan_id=plan.pk, actor=request.user, **form.cleaned_data)
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                return redirect("devices:detail", pk=plan.device_id)
    else:
        form = CompleteMaintenanceForm()
    return render(request, "maintenance/complete.html", {"form": form, "plan": plan})
