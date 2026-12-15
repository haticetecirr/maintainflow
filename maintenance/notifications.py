"""Uygulama içi bildirimler (Observer kalıbının "observer" tarafı).

work_order_event sinyaline abone olur ve her olay için kime hangi mesajın gideceğine
karar verir. İş kuralları (services.py) bildirim ayrıntılarını bilmez; bildirim metni
veya alıcıları değiştiğinde yalnızca bu dosya değişir.
Abonelik MaintenanceConfig.ready() içinde bu modül içe aktarılarak yapılır.
"""
from django.dispatch import receiver

from .events import WorkOrderEvent as E
from .events import work_order_event
from .models import Notification, User


def supervisors():
    return User.objects.filter(role=User.Role.SUPERVISOR, is_active=True)


def _send(users, message, work_order):
    Notification.objects.bulk_create(
        [Notification(user=u, message=message, work_order=work_order) for u in users]
    )


def reporting_operator(wo):
    """Arızayı bildiren operatör (planlı bakımda ve süpervizör bildiriminde yok)."""
    user = wo.reported_by
    if user and user.role == User.Role.OPERATOR and user.is_active:
        return [user]
    return []


def _reported(wo, **_):
    yield supervisors(), f"Yeni arıza bildirimi: {wo.equipment.code} - {wo.title}"


def _assigned(wo, previous_assignee=None, **_):
    yield [wo.assigned_to], (
        f"Size iş atandı: {wo.number} {wo.equipment.code} ({wo.get_priority_display()})"
    )
    if previous_assignee and previous_assignee != wo.assigned_to:
        yield [previous_assignee], f"{wo.number} başka bir teknisyene devredildi."
    if previous_assignee is None:
        yield reporting_operator(wo), f"Bildirdiğiniz arıza {wo.number} incelendi ve bir teknisyene atandı."


def _priority_changed(wo, **_):
    if wo.assigned_to:
        yield [wo.assigned_to], f"{wo.number} önceliği {wo.get_priority_display()} oldu."


def _completed(wo, **_):
    yield supervisors(), f"{wo.number} tamamlandı, onayınızı bekliyor."
    yield reporting_operator(wo), f"Bildirdiğiniz arıza {wo.number} giderildi."


def _reopened(wo, note="", **_):
    if wo.assigned_to:
        yield [wo.assigned_to], f"{wo.number} yeniden açıldı: {note}"


def _maintenance_due(wo, **_):
    eq = wo.equipment
    yield supervisors(), (
        f"Planlı bakım hatırlatması: {eq.code} bakım tarihi {eq.next_service_date:%d.%m.%Y}"
    )


# Olay -> alıcı ve mesaj üreten fonksiyon. Yeni bir olay için buraya bir satır eklenir.
RULES = {
    E.REPORTED: _reported,
    E.ASSIGNED: _assigned,
    E.PRIORITY_CHANGED: _priority_changed,
    E.COMPLETED: _completed,
    E.REOPENED: _reopened,
    E.MAINTENANCE_DUE: _maintenance_due,
}


@receiver(work_order_event, dispatch_uid="maintenance.notifications")
def create_notifications(sender, event, work_order, actor=None, **extra):
    rule = RULES.get(event)
    if rule is None:
        return
    for users, message in rule(work_order, **extra):
        _send(users, message, work_order)
