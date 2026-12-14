"""İş emri olayları (Observer kalıbının "subject" tarafı).

services.py bir iş emrinde önemli bir şey olduğunda (bildirim, atama, öncelik değişimi,
tamamlama, yeniden açma, planlı bakım üretimi) yalnızca bir olay yayınlar. Olaya kimin
nasıl tepki vereceğini bilmez. Tepki veren "observer"lar Django'nun Signal mekanizmasıyla
abone olur (bkz. notifications.py). Yeni bir tepki eklemek için services.py değişmez.
"""
from django.dispatch import Signal

# Gönderilen argümanlar: event (WorkOrderEvent), work_order, actor (User veya None = sistem)
# ve olaya özgü ek bilgiler (ör. previous_assignee, note).
work_order_event = Signal()


class WorkOrderEvent:
    REPORTED = "reported"
    ASSIGNED = "assigned"
    PRIORITY_CHANGED = "priority_changed"
    COMPLETED = "completed"
    REOPENED = "reopened"
    MAINTENANCE_DUE = "maintenance_due"


def publish(event, work_order, actor=None, **extra):
    """Olayı tüm abonelere iletir. Abone yoksa hiçbir şey yapmaz."""
    work_order_event.send(sender=publish, event=event, work_order=work_order, actor=actor, **extra)
