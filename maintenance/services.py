"""İş kuralları.

Bir iş emrinin durumu yalnızca bu modüldeki fonksiyonlarla değiştirilir.
Her fonksiyon:
  * kullanıcının rolünü ve geçişin geçerliliğini kontrol eder,
  * değişikliği kim/ne zaman bilgisiyle StatusChange olarak kaydeder,
  * ilgili makinenin durumunu (Çalışıyor / Bakımda / Arızalı) yeniden hesaplar.
Böylece acil onarımlar, planlı bakımlar ve makine kullanılabilirliği her zaman
birbiriyle tutarlı kalır.
"""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from .models import Equipment, Notification, PartUsage, StatusChange, User, WorkOrder

S = WorkOrder.Status
Role = User.Role

# İzin verilen durum geçişleri: mevcut durum -> gidilebilecek durumlar
TRANSITIONS = {
    S.OPEN: {S.ASSIGNED, S.CLOSED},  # atama veya geçersiz/mükerrer bildirimi kapatma
    S.ASSIGNED: {S.IN_PROGRESS, S.ASSIGNED},  # başlama veya başka teknisyene atama
    S.IN_PROGRESS: {S.COMPLETED, S.ASSIGNED},  # tamamlama veya başka teknisyene devretme
    S.COMPLETED: {S.CLOSED, S.REOPENED},
    S.CLOSED: {S.REOPENED},
    S.REOPENED: {S.ASSIGNED},
}


class TransitionError(Exception):
    """Geçersiz durum geçişi veya eksik bilgi."""


# --------------------------------------------------------------------------- #
# Yardımcılar
# --------------------------------------------------------------------------- #
def _require_role(user, *roles):
    if user.role not in roles:
        raise PermissionDenied("Bu işlem için yetkiniz yok.")


def _lock(work_order):
    """Eşzamanlı güncellemelerde son durumu okumak için kaydı kilitler."""
    return WorkOrder.objects.select_for_update().get(pk=work_order.pk)


def _record(work_order, from_status, to_status, user, note=""):
    StatusChange.objects.create(
        work_order=work_order,
        from_status=from_status,
        to_status=to_status,
        changed_by=user,
        changed_at=timezone.now(),
        note=note,
    )


def _move(work_order, new_status, user, note=""):
    old = work_order.status
    if new_status not in TRANSITIONS.get(old, set()):
        raise TransitionError(
            f"'{S(old).label}' durumundan '{S(new_status).label}' durumuna geçilemez."
        )
    work_order.status = new_status
    _record(work_order, old, new_status, user, note)


def _notify(users, message, work_order=None):
    Notification.objects.bulk_create(
        [Notification(user=u, message=message, work_order=work_order) for u in users]
    )


def _supervisors():
    return User.objects.filter(role=Role.SUPERVISOR, is_active=True)


def due_date_for(priority, start=None):
    start = start or timezone.localdate()
    return start + timedelta(days=WorkOrder.PRIORITY_DUE_DAYS[priority])


def refresh_equipment_status(equipment):
    """Makine durumunu açık iş emirlerinden hesaplar.

    * Üretimi durduran ya da acil öncelikli açık bir onarım varsa  -> Arızalı
    * Aksi halde üzerinde çalışılan (Devam ediyor) bir iş varsa      -> Bakımda
    * Hiçbiri yoksa                                                 -> Çalışıyor
    """
    active = equipment.work_orders.filter(status__in=WorkOrder.ACTIVE_STATUSES)
    urgent = active.filter(kind=WorkOrder.Kind.CORRECTIVE).filter(
        Q(production_impact=WorkOrder.Impact.STOPPED) | Q(priority=WorkOrder.Priority.URGENT)
    )
    if urgent.exists():
        status = Equipment.Status.DOWN
    elif active.filter(status=S.IN_PROGRESS).exists():
        status = Equipment.Status.UNDER_MAINTENANCE
    else:
        status = Equipment.Status.OPERATIONAL
    if equipment.status != status:
        equipment.status = status
        equipment.save(update_fields=["status"])
    return status


def _technician(user):
    if user is None or user.role != Role.TECHNICIAN or not user.is_active:
        raise TransitionError("İş yalnızca aktif bir teknisyene atanabilir.")
    return user


# --------------------------------------------------------------------------- #
# Operatör
# --------------------------------------------------------------------------- #
@transaction.atomic
def report_fault(user, equipment, title, description, production_impact, photo=None):
    _require_role(user, Role.OPERATOR, Role.SUPERVISOR)
    wo = WorkOrder.objects.create(
        equipment=equipment,
        kind=WorkOrder.Kind.CORRECTIVE,
        title=title,
        description=description,
        production_impact=production_impact,
        photo=photo or "",
        reported_by=user,
    )
    _record(wo, "", S.OPEN, user, "Arıza bildirildi.")
    refresh_equipment_status(equipment)
    _notify(_supervisors(), f"Yeni arıza bildirimi: {equipment.code} - {title}", wo)
    return wo


# --------------------------------------------------------------------------- #
# Süpervizör
# --------------------------------------------------------------------------- #
@transaction.atomic
def assign(user, work_order, technician, priority, due_date=None, note=""):
    """Talebi inceler: öncelik verir, teknisyen atar (ilk atama, yeniden atama veya devretme)."""
    _require_role(user, Role.SUPERVISOR)
    wo = _lock(work_order)
    technician = _technician(technician)
    priority = WorkOrder.Priority(int(priority))

    previous_tech = wo.assigned_to
    # Yeniden açılan işin hedef tarihi yeniden açılma gününden itibaren hesaplanır.
    start = timezone.localdate() if wo.status == S.REOPENED else timezone.localtime(wo.created_at).date()
    reopened = wo.status == S.REOPENED
    _move(wo, S.ASSIGNED, user, note or f"{technician} atandı, öncelik: {priority.label}.")
    if due_date:
        wo.due_date = due_date
    elif wo.kind == WorkOrder.Kind.CORRECTIVE and (
        reopened or wo.priority != priority or wo.due_date is None
    ):
        wo.due_date = due_date_for(priority, start)
    wo.priority = priority
    wo.assigned_to = technician
    wo.save()
    refresh_equipment_status(wo.equipment)

    _notify([technician], f"Size iş atandı: {wo.number} {wo.equipment.code} ({priority.label})", wo)
    if previous_tech and previous_tech != technician:
        _notify([previous_tech], f"{wo.number} başka bir teknisyene devredildi.", wo)
    return wo


@transaction.atomic
def change_priority(user, work_order, priority, note=""):
    """Öncelik değiştiğinde hedef tarih ve makine durumu da güncellenir."""
    _require_role(user, Role.SUPERVISOR)
    wo = _lock(work_order)
    if not wo.is_active:
        raise TransitionError("Yalnızca açık işlerin önceliği değiştirilebilir.")
    priority = WorkOrder.Priority(int(priority))
    if wo.priority == priority:
        return wo
    old_label = wo.get_priority_display() or "Yok"
    wo.priority = priority
    if wo.kind == WorkOrder.Kind.CORRECTIVE:
        wo.due_date = due_date_for(priority, timezone.localtime(wo.created_at).date())
    wo.save()
    _record(
        wo, wo.status, wo.status, user,
        f"Öncelik değişti: {old_label} → {priority.label}. {note}".strip(),
    )
    refresh_equipment_status(wo.equipment)
    if wo.assigned_to:
        _notify([wo.assigned_to], f"{wo.number} önceliği {priority.label} oldu.", wo)
    return wo


@transaction.atomic
def close(user, work_order, note=""):
    """Tamamlanan işi onaylayıp kapatır ya da açık (geçersiz/mükerrer) bildirimi kapatır."""
    _require_role(user, Role.SUPERVISOR)
    wo = _lock(work_order)
    if wo.status == S.OPEN and not note.strip():
        raise TransitionError("Atanmadan kapatılan bildirim için gerekçe yazılmalı.")
    _move(wo, S.CLOSED, user, note or "İş onaylandı ve kapatıldı.")
    wo.closed_at = timezone.now()
    wo.save()
    refresh_equipment_status(wo.equipment)
    return wo


@transaction.atomic
def reopen(user, work_order, note):
    _require_role(user, Role.SUPERVISOR)
    if not note or not note.strip():
        raise TransitionError("Yeniden açma gerekçesi yazılmalı.")
    wo = _lock(work_order)
    _move(wo, S.REOPENED, user, note)
    wo.reopen_count += 1
    wo.closed_at = None
    wo.save()
    refresh_equipment_status(wo.equipment)
    if wo.assigned_to:
        _notify([wo.assigned_to], f"{wo.number} yeniden açıldı: {note}", wo)
    return wo


# --------------------------------------------------------------------------- #
# Teknisyen
# --------------------------------------------------------------------------- #
def _require_assignee(user, wo):
    _require_role(user, Role.TECHNICIAN)
    if wo.assigned_to_id != user.pk:
        raise PermissionDenied("Bu iş size atanmamış.")


@transaction.atomic
def start_work(user, work_order):
    wo = _lock(work_order)
    _require_assignee(user, wo)
    _move(wo, S.IN_PROGRESS, user, "Çalışmaya başlandı.")
    wo.save()
    refresh_equipment_status(wo.equipment)
    return wo


@transaction.atomic
def save_report(user, work_order, findings, actions_taken, completion_notes=""):
    """Çalışma sırasında bulgu ve işlemleri kaydeder (durum değişmez)."""
    wo = _lock(work_order)
    _require_assignee(user, wo)
    if wo.status != S.IN_PROGRESS:
        raise TransitionError("Rapor yalnızca devam eden işlerde güncellenebilir.")
    wo.findings = findings
    wo.actions_taken = actions_taken
    wo.completion_notes = completion_notes
    wo.save(update_fields=["findings", "actions_taken", "completion_notes"])
    return wo


@transaction.atomic
def add_part(user, work_order, name, quantity):
    wo = _lock(work_order)
    _require_assignee(user, wo)
    if wo.status != S.IN_PROGRESS:
        raise TransitionError("Parça yalnızca devam eden işlere eklenebilir.")
    if int(quantity) < 1:
        raise TransitionError("Adet en az 1 olmalı.")
    return PartUsage.objects.create(work_order=wo, name=name, quantity=quantity, added_by=user)


@transaction.atomic
def complete(user, work_order, findings, actions_taken, completion_notes):
    wo = _lock(work_order)
    _require_assignee(user, wo)
    if not (findings.strip() and actions_taken.strip() and completion_notes.strip()):
        raise TransitionError("Bulgular, yapılan işlemler ve tamamlama notu doldurulmalı.")
    _move(wo, S.COMPLETED, user, completion_notes)
    wo.findings = findings
    wo.actions_taken = actions_taken
    wo.completion_notes = completion_notes
    wo.completed_at = timezone.now()
    wo.save()

    if wo.kind == WorkOrder.Kind.PREVENTIVE:
        # Planlı bakım yapıldı: bir sonraki bakım tarihi buradan hesaplanır.
        eq = wo.equipment
        today = timezone.localdate()
        eq.last_service_date = today
        eq.next_service_date = today + timedelta(days=eq.service_interval_days)
        eq.save(update_fields=["last_service_date", "next_service_date"])

    refresh_equipment_status(wo.equipment)
    _notify(_supervisors(), f"{wo.number} tamamlandı, onayınızı bekliyor.", wo)
    return wo


# --------------------------------------------------------------------------- #
# Planlı bakım (otomatik)
# --------------------------------------------------------------------------- #
@transaction.atomic
def generate_due_maintenance(today=None):
    """Bakım tarihi yaklaşan/geçen makineler için planlı bakım iş emri ve hatırlatma oluşturur.

    Aynı makine için bitmemiş bir planlı bakım zaten varsa yenisi açılmaz,
    bu yüzden fonksiyon defalarca çalıştırılabilir.
    """
    today = today or timezone.localdate()
    horizon = today + timedelta(days=settings.MAINTENANCE_REMINDER_DAYS)
    pending = WorkOrder.objects.filter(
        kind=WorkOrder.Kind.PREVENTIVE, status__in=WorkOrder.ACTIVE_STATUSES
    ).values("equipment_id")
    due = (
        Equipment.objects.select_for_update()
        .filter(next_service_date__lte=horizon)
        .exclude(pk__in=pending)
    )
    created = []
    supervisors = list(_supervisors())
    for eq in due:
        wo = WorkOrder.objects.create(
            equipment=eq,
            kind=WorkOrder.Kind.PREVENTIVE,
            title=f"Periyodik bakım ({eq.service_interval_days} günlük)",
            description=f"{eq.name} için planlı bakım. Bakım tarihi: {eq.next_service_date:%d.%m.%Y}.",
            priority=WorkOrder.Priority.MEDIUM,
            due_date=eq.next_service_date,
        )
        _record(wo, "", S.OPEN, None, "Planlı bakım görevi sistem tarafından oluşturuldu.")
        _notify(
            supervisors,
            f"Planlı bakım hatırlatması: {eq.code} bakım tarihi {eq.next_service_date:%d.%m.%Y}",
            wo,
        )
        created.append(wo)
    return created


# --------------------------------------------------------------------------- #
# Dashboard sorguları
# --------------------------------------------------------------------------- #
def overdue_work_orders():
    return WorkOrder.objects.filter(
        status__in=WorkOrder.ACTIVE_STATUSES, due_date__lt=timezone.localdate()
    ).select_related("equipment", "assigned_to").order_by("priority", "due_date")


def repeated_failures():
    since = timezone.now() - timedelta(days=settings.REPEATED_FAILURE_WINDOW_DAYS)
    return (
        Equipment.objects.annotate(
            failures=Count(
                "work_orders",
                filter=Q(work_orders__kind=WorkOrder.Kind.CORRECTIVE)
                & Q(work_orders__created_at__gte=since),
            ),
            reopens=Count(
                "work_orders",
                filter=Q(work_orders__reopen_count__gt=0) & Q(work_orders__created_at__gte=since),
            ),
        )
        .filter(failures__gte=settings.REPEATED_FAILURE_THRESHOLD)
        .select_related("category")
        .order_by("-failures", "code")
    )
