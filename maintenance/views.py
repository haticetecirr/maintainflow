from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import services
from .forms import (
    AssignForm, EquipmentForm, FaultReportForm, NoteForm, PartForm, PriorityForm,
    TechnicianReportForm,
)
from .models import Category, Equipment, User, WorkOrder

Role = User.Role
S = WorkOrder.Status


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def _wo_queryset():
    return WorkOrder.objects.select_related("equipment", "assigned_to", "reported_by")


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
@login_required
def dashboard(request):
    # Planlı bakım görevleri sayfa açıldığında da kontrol edilir (tekrar açılmaz).
    services.generate_due_maintenance()

    today = timezone.localdate()
    user = request.user
    active = _wo_queryset().filter(status__in=WorkOrder.ACTIVE_STATUSES)

    status_counts = dict(
        WorkOrder.objects.exclude(status=S.CLOSED).values_list("status").annotate(n=Count("id"))
    )
    status_chart = [
        {"key": s.value, "label": s.label, "count": status_counts.get(s.value, 0)}
        for s in S if s != S.CLOSED
    ]
    chart_max = max([c["count"] for c in status_chart] + [1])
    for c in status_chart:
        c["pct"] = round(c["count"] * 100 / chart_max)

    eq_counts = dict(Equipment.objects.values_list("status").annotate(n=Count("id")))
    equipment_total = sum(eq_counts.values())
    equipment_chart = [
        {"key": s.value, "label": s.label, "count": eq_counts.get(s.value, 0),
         "pct": round(eq_counts.get(s.value, 0) * 100 / equipment_total) if equipment_total else 0}
        for s in Equipment.Status
    ]

    if user.is_supervisor:
        my_title = "İnceleme bekleyenler"
        my_items = active.filter(status__in=[S.OPEN, S.REOPENED]).order_by("priority", "created_at")
        my_items = list(my_items) + list(_wo_queryset().filter(status=S.COMPLETED))
    elif user.is_technician:
        my_title = "Bana atanan işler"
        my_items = active.filter(assigned_to=user).order_by("priority", "due_date")
    else:
        my_title = "Bildirdiğim açık arızalar"
        my_items = active.filter(reported_by=user)

    context = {
        "stats": {
            "active": active.count(),
            "overdue": services.overdue_work_orders().count(),
            "down": eq_counts.get(Equipment.Status.DOWN, 0),
            "reopened": active.filter(reopen_count__gt=0).count(),
        },
        "my_title": my_title,
        "my_items": my_items[:8],
        "overdue": services.overdue_work_orders()[:8],
        "unfinished": active.filter(Q(reopen_count__gt=0) | Q(status=S.IN_PROGRESS))
        .order_by("-reopen_count", "due_date")[:8],
        "repeated": services.repeated_failures()[:6],
        "upcoming": Equipment.objects.filter(next_service_date__lte=today + timedelta(days=30))
        .order_by("next_service_date")[:6],
        "down_equipment": Equipment.objects.filter(status=Equipment.Status.DOWN),
        "status_chart": status_chart,
        "equipment_chart": equipment_chart,
        "equipment_total": equipment_total,
        "today": today,
    }
    return render(request, "maintenance/dashboard.html", context)


# --------------------------------------------------------------------------- #
# Ekipman
# --------------------------------------------------------------------------- #
@login_required
def equipment_list(request):
    items = Equipment.objects.select_related("category").annotate(
        active_count=Count("work_orders", filter=Q(work_orders__status__in=WorkOrder.ACTIVE_STATUSES))
    )
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    if q:
        items = items.filter(Q(code__icontains=q) | Q(name__icontains=q) | Q(location__icontains=q))
    if category:
        items = items.filter(category_id=category)
    if status:
        items = items.filter(status=status)
    return render(request, "maintenance/equipment_list.html", {
        "items": items,
        "categories": Category.objects.all(),
        "statuses": Equipment.Status.choices,
        "filters": {"q": q, "category": category, "status": status},
        "today": timezone.localdate(),
    })


@login_required
def equipment_detail(request, pk):
    eq = get_object_or_404(Equipment.objects.select_related("category"), pk=pk)
    orders = _wo_queryset().filter(equipment=eq).prefetch_related("parts")
    return render(request, "maintenance/equipment_detail.html", {
        "eq": eq,
        "active_orders": [o for o in orders if o.is_active],
        "history": [o for o in orders if not o.is_active],
        "failure_count": orders.filter(kind=WorkOrder.Kind.CORRECTIVE).count(),
        "today": timezone.localdate(),
    })


@role_required(Role.SUPERVISOR)
def equipment_form(request, pk=None):
    eq = get_object_or_404(Equipment, pk=pk) if pk else None
    form = EquipmentForm(request.POST or None, instance=eq)
    if request.method == "POST" and form.is_valid():
        eq = form.save()
        messages.success(request, f"{eq.code} kaydedildi.")
        return redirect("equipment_detail", pk=eq.pk)
    return render(request, "maintenance/equipment_form.html", {"form": form, "eq": eq})


# --------------------------------------------------------------------------- #
# İş emirleri
# --------------------------------------------------------------------------- #
@login_required
def workorder_list(request):
    user = request.user
    default_scope = "all" if user.is_supervisor else "mine"
    scope = request.GET.get("scope", default_scope)
    status = request.GET.get("status", "")
    kind = request.GET.get("kind", "")
    items = _wo_queryset()
    if scope == "mine":
        items = items.filter(assigned_to=user) if user.is_technician else items.filter(reported_by=user)
    if status == "active":
        items = items.filter(status__in=WorkOrder.ACTIVE_STATUSES)
    elif status == "overdue":
        items = items.filter(status__in=WorkOrder.ACTIVE_STATUSES, due_date__lt=timezone.localdate())
    elif status:
        items = items.filter(status=status)
    if kind:
        items = items.filter(kind=kind)
    return render(request, "maintenance/workorder_list.html", {
        "items": items,
        "statuses": S.choices,
        "kinds": WorkOrder.Kind.choices,
        "filters": {"scope": scope, "status": status, "kind": kind},
        "show_scope": not user.is_supervisor,
    })


@login_required
def workorder_detail(request, pk):
    wo = get_object_or_404(_wo_queryset(), pk=pk)
    user = request.user
    is_assignee = user.is_technician and wo.assigned_to_id == user.pk
    ctx = {
        "wo": wo,
        "history": wo.history.select_related("changed_by"),
        "parts": wo.parts.select_related("added_by"),
        "is_assignee": is_assignee,
    }
    if user.is_supervisor:
        ctx["can_assign"] = wo.status in (S.OPEN, S.ASSIGNED, S.IN_PROGRESS, S.REOPENED)
        ctx["assign_form"] = AssignForm(initial={
            "technician": wo.assigned_to_id,
            "priority": wo.priority or WorkOrder.Priority.MEDIUM,
            "due_date": wo.due_date if wo.kind == WorkOrder.Kind.PREVENTIVE else None,
        })
        ctx["priority_form"] = PriorityForm(initial={"priority": wo.priority})
        ctx["note_form"] = NoteForm()
    if is_assignee and wo.status == S.IN_PROGRESS:
        ctx["report_form"] = TechnicianReportForm(instance=wo)
        ctx["part_form"] = PartForm()
    return render(request, "maintenance/workorder_detail.html", ctx)


@role_required(Role.OPERATOR, Role.SUPERVISOR)
def report_fault(request):
    initial = {"equipment": request.GET.get("equipment")}
    form = FaultReportForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        wo = services.report_fault(
            request.user, d["equipment"], d["title"], d["description"],
            d["production_impact"], d.get("photo"),
        )
        messages.success(request, f"{wo.number} numaralı arıza bildirimi oluşturuldu.")
        return redirect("workorder_detail", pk=wo.pk)
    return render(request, "maintenance/report_fault.html", {"form": form})


def _action(request, pk, form_class, run, success):
    """İş emri üzerindeki POST işlemleri için ortak akış."""
    wo = get_object_or_404(WorkOrder, pk=pk)
    form = form_class(request.POST) if form_class else None
    if form is not None and not form.is_valid():
        for errors in form.errors.values():
            messages.error(request, " ".join(errors))
        return redirect("workorder_detail", pk=pk)
    try:
        run(wo, form.cleaned_data if form else {})
        messages.success(request, success)
    except services.TransitionError as exc:
        messages.error(request, str(exc))
    return redirect("workorder_detail", pk=pk)


@require_POST
@role_required(Role.SUPERVISOR)
def workorder_assign(request, pk):
    return _action(request, pk, AssignForm, lambda wo, d: services.assign(
        request.user, wo, d["technician"], d["priority"], d.get("due_date"), d.get("note", "")
    ), "Teknisyen atandı.")


@require_POST
@role_required(Role.SUPERVISOR)
def workorder_priority(request, pk):
    return _action(request, pk, PriorityForm, lambda wo, d: services.change_priority(
        request.user, wo, d["priority"], d.get("note", "")
    ), "Öncelik güncellendi.")


@require_POST
@role_required(Role.SUPERVISOR)
def workorder_close(request, pk):
    return _action(request, pk, NoteForm, lambda wo, d: services.close(
        request.user, wo, d.get("note", "")
    ), "İş emri kapatıldı.")


@require_POST
@role_required(Role.SUPERVISOR)
def workorder_reopen(request, pk):
    return _action(request, pk, NoteForm, lambda wo, d: services.reopen(
        request.user, wo, d.get("note", "")
    ), "İş emri yeniden açıldı.")


@require_POST
@role_required(Role.TECHNICIAN)
def workorder_start(request, pk):
    return _action(request, pk, None, lambda wo, d: services.start_work(request.user, wo),
                   "Çalışmaya başlandı.")


@require_POST
@role_required(Role.TECHNICIAN)
def workorder_report(request, pk):
    if request.POST.get("action") == "complete":
        run, msg = services.complete, "İş tamamlandı, süpervizör onayına gönderildi."
    else:
        run, msg = services.save_report, "Rapor kaydedildi."

    def go(wo, d):
        run(request.user, wo, d["findings"], d["actions_taken"], d["completion_notes"])

    return _action(request, pk, _ReportForm, go, msg)


class _ReportForm(TechnicianReportForm):
    """Teknisyen raporu, model örneği olmadan yalnızca doğrulama için."""

    def __init__(self, data):
        super().__init__(data, instance=WorkOrder())


@require_POST
@role_required(Role.TECHNICIAN)
def workorder_add_part(request, pk):
    return _action(request, pk, PartForm, lambda wo, d: services.add_part(
        request.user, wo, d["name"], d["quantity"]
    ), "Parça eklendi.")


# --------------------------------------------------------------------------- #
# Bildirimler
# --------------------------------------------------------------------------- #
@login_required
def notifications(request):
    items = list(request.user.notifications.select_related("work_order")[:100])
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return render(request, "maintenance/notifications.html", {"items": items})
