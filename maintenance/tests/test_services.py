"""Birim testleri: services.py iş kuralları (durum geçişleri, roller, makine durumu,
planlı bakım, panel sorguları). View katmanı kullanılmaz; servis fonksiyonları doğrudan çağrılır."""
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from maintenance import services
from maintenance.models import Equipment, Notification, StatusChange, WorkOrder

from .base import BaseTestCase, Impact, P, S


class WorkflowTests(BaseTestCase):
    def test_full_lifecycle_records_history_with_author(self):
        wo = self.report()
        wo = self.full_cycle_to_completed(wo)
        wo = services.close(self.sup, wo)
        self.assertEqual(wo.status, S.CLOSED)
        history = list(wo.history.values_list("to_status", "changed_by__username"))
        self.assertEqual(
            history,
            [(S.OPEN, "op"), (S.ASSIGNED, "sup"), (S.IN_PROGRESS, "tech"),
             (S.COMPLETED, "tech"), (S.CLOSED, "sup")],
        )
        self.assertIsNotNone(wo.completed_at)
        self.assertIsNotNone(wo.closed_at)

    def test_invalid_transitions_are_rejected(self):
        wo = self.report()
        with self.assertRaises(services.TransitionError):
            services.reopen(self.sup, wo, "neden")  # Açık -> Yeniden açıldı yok
        wo = services.assign(self.sup, wo, self.tech, P.LOW)
        with self.assertRaises(services.TransitionError):
            services.complete(self.tech, wo, "a", "b", "c")  # başlamadan tamamlanamaz
        with self.assertRaises(services.TransitionError):
            services.close(self.sup, wo)  # atanmış iş doğrudan kapatılamaz

    def test_role_permissions(self):
        wo = self.report()
        with self.assertRaises(PermissionDenied):
            services.assign(self.operator, wo, self.tech, P.LOW)
        with self.assertRaises(PermissionDenied):
            services.report_fault(self.tech, self.eq, "x", "y", Impact.NONE)
        wo = services.assign(self.sup, wo, self.tech, P.LOW)
        with self.assertRaises(PermissionDenied):
            services.start_work(self.tech2, wo)  # başkasına atanmış iş

    def test_only_technicians_can_be_assigned(self):
        wo = self.report()
        with self.assertRaises(services.TransitionError):
            services.assign(self.sup, wo, self.operator, P.LOW)

    def test_completion_requires_report_fields(self):
        wo = services.start_work(self.tech, services.assign(self.sup, self.report(), self.tech, P.LOW))
        with self.assertRaises(services.TransitionError):
            services.complete(self.tech, wo, "bulgu", "", "not")
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.IN_PROGRESS)

    def test_reopen_requires_note_and_is_counted(self):
        wo = services.close(self.sup, self.full_cycle_to_completed(self.report()))
        with self.assertRaises(services.TransitionError):
            services.reopen(self.sup, wo, "  ")
        wo = services.reopen(self.sup, wo, "Arıza tekrarladı")
        self.assertEqual((wo.status, wo.reopen_count), (S.REOPENED, 1))
        self.assertIsNone(wo.closed_at)
        wo = services.assign(self.sup, wo, self.tech, P.HIGH)
        self.assertEqual(wo.status, S.ASSIGNED)
        self.assertEqual(wo.due_date, timezone.localdate() + timedelta(days=3))

    def test_open_report_can_be_rejected_only_with_reason(self):
        wo = self.report()
        with self.assertRaises(services.TransitionError):
            services.close(self.sup, wo, "")
        wo = services.close(self.sup, wo, "Mükerrer bildirim")
        self.assertEqual(wo.status, S.CLOSED)

    def test_reassign_in_progress_hands_over(self):
        wo = services.start_work(self.tech, services.assign(self.sup, self.report(), self.tech, P.LOW))
        wo = services.assign(self.sup, wo, self.tech2, P.LOW)
        self.assertEqual((wo.status, wo.assigned_to), (S.ASSIGNED, self.tech2))
        self.assertTrue(Notification.objects.filter(user=self.tech, work_order=wo).exists())

    def test_parts_only_while_in_progress(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        with self.assertRaises(services.TransitionError):
            services.add_part(self.tech, wo, "Rulman", 1)
        wo = services.start_work(self.tech, wo)
        services.add_part(self.tech, wo, "Rulman 6204", 2)
        self.assertEqual(wo.parts.get().quantity, 2)

    def test_history_is_immutable(self):
        entry = self.report().history.first()
        entry.note = "değişti"
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()
        self.assertEqual(StatusChange.objects.count(), 1)


class EquipmentConsistencyTests(BaseTestCase):
    def status(self):
        self.eq.refresh_from_db()
        return self.eq.status

    def test_production_stop_marks_equipment_down_until_completed(self):
        wo = self.report(Impact.STOPPED)
        self.assertEqual(self.status(), Equipment.Status.DOWN)
        self.full_cycle_to_completed(wo)
        self.assertEqual(self.status(), Equipment.Status.OPERATIONAL)

    def test_priority_change_updates_status_and_due_date(self):
        wo = services.assign(self.sup, self.report(Impact.REDUCED), self.tech, P.LOW)
        self.assertEqual(self.status(), Equipment.Status.OPERATIONAL)
        created = timezone.localtime(wo.created_at).date()
        self.assertEqual(wo.due_date, created + timedelta(days=14))

        wo = services.change_priority(self.sup, wo, P.URGENT)
        self.assertEqual(self.status(), Equipment.Status.DOWN)
        self.assertEqual(wo.due_date, created + timedelta(days=1))

        services.change_priority(self.sup, wo, P.MEDIUM)
        self.assertEqual(self.status(), Equipment.Status.OPERATIONAL)

    def test_work_in_progress_marks_under_maintenance(self):
        wo = services.assign(self.sup, self.report(Impact.NONE), self.tech, P.LOW)
        services.start_work(self.tech, wo)
        self.assertEqual(self.status(), Equipment.Status.UNDER_MAINTENANCE)

    def test_urgent_repair_wins_over_planned_maintenance(self):
        services.generate_due_maintenance(today=self.eq.next_service_date)
        pm = self.eq.work_orders.get(kind=WorkOrder.Kind.PREVENTIVE)
        services.start_work(self.tech, services.assign(self.sup, pm, self.tech, P.MEDIUM))
        self.assertEqual(self.status(), Equipment.Status.UNDER_MAINTENANCE)
        self.report(Impact.STOPPED)
        self.assertEqual(self.status(), Equipment.Status.DOWN)

    def test_reopen_of_urgent_repair_marks_equipment_down_again(self):
        wo = self.full_cycle_to_completed(self.report(Impact.STOPPED))
        self.assertEqual(self.status(), Equipment.Status.OPERATIONAL)
        services.reopen(self.sup, wo, "Tekrar durdu")
        self.assertEqual(self.status(), Equipment.Status.DOWN)


class PlannedMaintenanceTests(BaseTestCase):
    def test_generates_task_and_reminder_once(self):
        today = self.eq.next_service_date - timedelta(days=3)
        created = services.generate_due_maintenance(today=today)
        self.assertEqual(len(created), 1)
        wo = created[0]
        self.assertEqual((wo.kind, wo.status, wo.due_date),
                         (WorkOrder.Kind.PREVENTIVE, S.OPEN, self.eq.next_service_date))
        self.assertIsNone(wo.history.get().changed_by)  # sistem
        self.assertTrue(Notification.objects.filter(user=self.sup, work_order=wo).exists())
        # tekrar çalıştırmak yeni görev açmaz
        self.assertEqual(services.generate_due_maintenance(today=today), [])

    def test_not_generated_too_early(self):
        today = self.eq.next_service_date - timedelta(days=30)
        self.assertEqual(services.generate_due_maintenance(today=today), [])

    def test_completion_schedules_next_service(self):
        services.generate_due_maintenance(today=self.eq.next_service_date)
        pm = self.eq.work_orders.get(kind=WorkOrder.Kind.PREVENTIVE)
        self.full_cycle_to_completed(pm)
        self.eq.refresh_from_db()
        today = timezone.localdate()
        self.assertEqual(self.eq.last_service_date, today)
        self.assertEqual(self.eq.next_service_date, today + timedelta(days=30))



class DashboardQueryTests(BaseTestCase):
    def test_overdue_and_repeated_failures(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.URGENT)
        WorkOrder.objects.filter(pk=wo.pk).update(due_date=timezone.localdate() - timedelta(days=1))
        self.assertEqual(list(services.overdue_work_orders()), [wo])

        self.report()
        eq = services.repeated_failures().get()
        self.assertEqual((eq, eq.failures), (self.eq, 2))


class ServiceErrorScenarioTests(BaseTestCase):
    """Geçersiz girişler ve sınır durumları."""

    def test_priority_of_finished_work_cannot_change(self):
        wo = services.close(self.sup, self.full_cycle_to_completed(self.report()))
        with self.assertRaises(services.TransitionError):
            services.change_priority(self.sup, wo, P.URGENT)

    def test_same_priority_is_a_no_op(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        before = wo.history.count()
        services.change_priority(self.sup, wo, P.LOW)
        self.assertEqual(wo.history.count(), before)

    def test_inactive_technician_cannot_be_assigned(self):
        self.tech2.is_active = False
        self.tech2.save()
        with self.assertRaises(services.TransitionError):
            services.assign(self.sup, self.report(), self.tech2, P.LOW)

    def test_part_quantity_must_be_positive(self):
        wo = services.start_work(self.tech, services.assign(self.sup, self.report(), self.tech, P.LOW))
        with self.assertRaises(services.TransitionError):
            services.add_part(self.tech, wo, "Rulman", 0)
        self.assertFalse(wo.parts.exists())

    def test_report_draft_only_while_in_progress(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        with self.assertRaises(services.TransitionError):
            services.save_report(self.tech, wo, "a", "b")

    def test_failed_action_leaves_no_history(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        before = StatusChange.objects.count()
        with self.assertRaises(services.TransitionError):
            services.close(self.sup, wo)
        self.assertEqual(StatusChange.objects.count(), before)


class PlannedMaintenanceCycleTests(BaseTestCase):
    def test_new_task_only_after_previous_one_is_finished(self):
        due = self.eq.next_service_date
        pm = services.generate_due_maintenance(today=due)[0]
        self.assertEqual(services.generate_due_maintenance(today=due), [])
        services.close(self.sup, self.full_cycle_to_completed(pm))
        self.eq.refresh_from_db()
        # Bakım yapıldı, bir sonraki tarih ileride: yeni görev açılmaz...
        self.assertEqual(services.generate_due_maintenance(today=timezone.localdate()), [])
        # ...tarihi yaklaşınca açılır.
        self.assertEqual(len(services.generate_due_maintenance(today=self.eq.next_service_date)), 1)

    def test_open_repair_does_not_block_planned_maintenance(self):
        self.report(Impact.STOPPED)
        created = services.generate_due_maintenance(today=self.eq.next_service_date)
        self.assertEqual(len(created), 1)
        self.eq.refresh_from_db()
        self.assertEqual(self.eq.status, Equipment.Status.DOWN)


class NotificationObserverTests(BaseTestCase):
    """Observer: servisler olay yayınlar, notifications.py bildirimi üretir."""

    def messages_for(self, user):
        return list(Notification.objects.filter(user=user).values_list("message", flat=True))

    def test_each_event_notifies_the_right_people(self):
        wo = self.report(Impact.STOPPED)
        self.assertIn("Yeni arıza bildirimi: CNC-01 - Ses var", self.messages_for(self.sup))
        services.assign(self.sup, wo, self.tech, P.HIGH)
        self.assertIn(f"Size iş atandı: {wo.number} CNC-01 (Yüksek)", self.messages_for(self.tech))
        services.change_priority(self.sup, wo, P.URGENT)
        self.assertIn(f"{wo.number} önceliği Acil oldu.", self.messages_for(self.tech))
        services.complete(self.tech, services.start_work(self.tech, wo), "a", "b", "c")
        self.assertIn(f"{wo.number} tamamlandı, onayınızı bekliyor.", self.messages_for(self.sup))
        services.reopen(self.sup, wo, "Tekrarladı")
        self.assertIn(f"{wo.number} yeniden açıldı: Tekrarladı", self.messages_for(self.tech))

    def test_reporting_operator_is_told_when_fault_is_assigned_and_fixed(self):
        wo = self.report()
        self.assertEqual(self.messages_for(self.operator), [])
        wo = services.assign(self.sup, wo, self.tech, P.HIGH)
        wo = services.assign(self.sup, wo, self.tech2, P.HIGH)  # devretme operatöre tekrar bildirilmez
        wo = services.start_work(self.tech2, wo)
        services.complete(self.tech2, wo, "a", "b", "c")
        self.assertCountEqual(self.messages_for(self.operator), [
            f"Bildirdiğiniz arıza {wo.number} incelendi ve bir teknisyene atandı.",
            f"Bildirdiğiniz arıza {wo.number} giderildi.",
        ])

    def test_no_operator_message_for_supervisor_reports_and_planned_maintenance(self):
        wo = services.report_fault(self.sup, self.eq, "Kaçak", "Yağ kaçağı", Impact.NONE)
        self.full_cycle_to_completed(wo)
        pm = services.generate_due_maintenance(today=self.eq.next_service_date)[0]
        self.full_cycle_to_completed(pm)
        self.assertEqual(self.messages_for(self.operator), [])
        self.assertFalse(Notification.objects.filter(message__startswith="Bildirdiğiniz").exists())

    def test_additional_observer_receives_events_without_service_changes(self):
        from maintenance.events import work_order_event

        received = []

        def listener(sender, event, work_order, actor=None, **extra):
            received.append((event, work_order.pk, actor))

        work_order_event.connect(listener)
        self.addCleanup(work_order_event.disconnect, listener)
        wo = self.report()
        services.assign(self.sup, wo, self.tech, P.LOW)
        self.assertEqual(received, [("reported", wo.pk, self.operator), ("assigned", wo.pk, self.sup)])

    def test_system_event_has_no_actor(self):
        pm = services.generate_due_maintenance(today=self.eq.next_service_date)[0]
        self.assertTrue(
            Notification.objects.filter(user=self.sup, work_order=pm,
                                        message__startswith="Planlı bakım hatırlatması").exists()
        )
