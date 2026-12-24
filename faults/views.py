from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import AssignForm, CloseForm, FaultForm, NoteForm, ReopenForm
from .models import Fault

MAX_ID = 2**63 - 1


def _is_valid_id(value):
    return value.isdecimal() and len(value) <= 19 and int(value) <= MAX_ID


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
        faults = faults.filter(device_id=device_id) if _is_valid_id(device_id) else faults.none()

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
                fault = services.create_fault(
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
    return _render_detail(request, pk)


def _render_detail(request, pk, note=""):
    fault = get_object_or_404(
        Fault.objects.visible_to(request.user).select_related("device", "reported_by", "assigned_to"),
        pk=pk,
    )
    events = fault.events.select_related("actor", "assignee")

    user = request.user
    is_assigned_technician = user.is_technician and fault.assigned_to_id == user.id
    can_assign = user.is_manager and fault.status in (
        Fault.Status.OPEN,
        Fault.Status.ASSIGNED,
        Fault.Status.IN_PROGRESS,
    )
    can_start = is_assigned_technician and fault.status == Fault.Status.ASSIGNED
    can_close = fault.status != Fault.Status.CLOSED and (
        user.is_manager or (is_assigned_technician and fault.status == Fault.Status.IN_PROGRESS)
    )
    can_reopen = user.is_manager and fault.status == Fault.Status.CLOSED

    return render(
        request,
        "faults/detail.html",
        {
            "fault": fault,
            "events": events,
            "can_assign": can_assign,
            "can_start": can_start,
            "can_close": can_close,
            "can_reopen": can_reopen,
            "assign_form": AssignForm() if can_assign else None,
            "close_form": CloseForm() if can_close else None,
            "reopen_form": ReopenForm() if can_reopen else None,
            "note_form": NoteForm(initial={"note": note}),
        },
    )


def _render_unsaved_note(request, note, status):
    """Kapatma reddedildiğinde kullanıcının yazdığı notu, arıza bilgisi vermeden geri gösterir."""
    return render(request, "faults/unsaved_note.html", {"note": note}, status=status)


@login_required
@require_POST
def fault_assign(request, pk):
    fault = get_object_or_404(Fault.objects.visible_to(request.user), pk=pk)
    form = AssignForm(request.POST)
    if form.is_valid():
        try:
            services.assign_fault(fault_id=fault.pk, actor=request.user, assignee=form.cleaned_data["assignee"])
        except services.InvalidTransition as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, "Geçerli bir teknisyen seçmelisiniz.")
    return redirect("faults:detail", pk=pk)


@login_required
@require_POST
def fault_start(request, pk):
    fault = get_object_or_404(Fault.objects.visible_to(request.user), pk=pk)
    try:
        services.start_fault(fault_id=fault.pk, actor=request.user)
    except services.InvalidTransition as exc:
        messages.error(request, str(exc))
    return redirect("faults:detail", pk=pk)


@login_required
@require_POST
def fault_close(request, pk):
    visible_faults = Fault.objects.visible_to(request.user)
    form = CloseForm(request.POST)
    if not form.is_valid():
        get_object_or_404(visible_faults, pk=pk)
        messages.error(request, "Çözüm notu zorunludur.")
        return redirect("faults:detail", pk=pk)

    note = form.cleaned_data["note"]
    if not visible_faults.filter(pk=pk).exists():
        return _render_unsaved_note(request, note, status=404)
    try:
        services.close_fault(fault_id=pk, actor=request.user, note=note)
    except PermissionDenied:
        return _render_unsaved_note(request, note, status=403)
    except services.InvalidTransition as exc:
        # Not, "Not ekle" alanında kalır; kullanıcı isterse arızaya ekler.
        messages.error(request, f"{exc} Yazdığınız metin “Not ekle” alanında duruyor.")
        return _render_detail(request, pk, note=note)
    return redirect("faults:detail", pk=pk)


@login_required
@require_POST
def fault_reopen(request, pk):
    fault = get_object_or_404(Fault.objects.visible_to(request.user), pk=pk)
    form = ReopenForm(request.POST)
    if form.is_valid():
        try:
            services.reopen_fault(fault_id=fault.pk, actor=request.user, reason=form.cleaned_data["reason"])
        except services.InvalidTransition as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, "Yeniden açma gerekçesi zorunludur.")
    return redirect("faults:detail", pk=pk)


@login_required
@require_POST
def fault_add_note(request, pk):
    fault = get_object_or_404(Fault.objects.visible_to(request.user), pk=pk)
    form = NoteForm(request.POST)
    if form.is_valid():
        try:
            services.add_note(fault_id=fault.pk, actor=request.user, note=form.cleaned_data["note"])
        except services.InvalidTransition as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, "Not boş olamaz.")
    return redirect("faults:detail", pk=pk)
