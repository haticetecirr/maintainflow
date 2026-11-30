import tempfile
from io import BytesIO, StringIO
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from . import services
from .models import Category, Equipment, Notification, StatusChange, User, WorkOrder

S = WorkOrder.Status
P = WorkOrder.Priority
Impact = WorkOrder.Impact


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.operator = User.objects.create_user("op", password="x", role=User.Role.OPERATOR)
        cls.tech = User.objects.create_user("tech", password="x", role=User.Role.TECHNICIAN)
        cls.tech2 = User.objects.create_user("tech2", password="x", role=User.Role.TECHNICIAN)
        cls.sup = User.objects.create_user("sup", password="x", role=User.Role.SUPERVISOR)
        cls.category = Category.objects.create(name="CNC")

    def setUp(self):
        self.eq = Equipment.objects.create(
            code="CNC-01", name="Torna", category=self.category, location="Hol A",
            service_interval_days=30, last_service_date=timezone.localdate(),
        )

    def report(self, impact=Impact.REDUCED):
        return services.report_fault(self.operator, self.eq, "Ses var", "Rulman sesi", impact)

    def full_cycle_to_completed(self, wo):
        wo = services.assign(self.sup, wo, self.tech, P.HIGH)
        wo = services.start_work(self.tech, wo)
        return services.complete(self.tech, wo, "Rulman aşınmış", "Rulman değişti", "Test edildi")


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

    def test_management_command(self):
        Equipment.objects.filter(pk=self.eq.pk).update(next_service_date=timezone.localdate())
        call_command("generate_maintenance", stdout=StringIO())
        self.assertEqual(self.eq.work_orders.filter(kind=WorkOrder.Kind.PREVENTIVE).count(), 1)


class DashboardQueryTests(BaseTestCase):
    def test_overdue_and_repeated_failures(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.URGENT)
        WorkOrder.objects.filter(pk=wo.pk).update(due_date=timezone.localdate() - timedelta(days=1))
        self.assertEqual(list(services.overdue_work_orders()), [wo])

        self.report()
        eq = services.repeated_failures().get()
        self.assertEqual((eq, eq.failures), (self.eq, 2))


class ViewTests(BaseTestCase):
    def test_login_required(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)

    def test_pages_render_for_each_role(self):
        wo = self.report()
        for user in (self.operator, self.tech, self.sup):
            self.client.force_login(user)
            for name, args in [("dashboard", []), ("equipment_list", []),
                               ("equipment_detail", [self.eq.pk]), ("workorder_list", []),
                               ("workorder_detail", [wo.pk]), ("notifications", [])]:
                resp = self.client.get(reverse(name, args=args))
                self.assertEqual(resp.status_code, 200, f"{user} {name}")

    def test_operator_reports_fault_via_form(self):
        self.client.force_login(self.operator)
        resp = self.client.post(reverse("report_fault"), {
            "equipment": self.eq.pk, "title": "Yağ kaçağı", "description": "Alttan yağ damlıyor",
            "production_impact": Impact.STOPPED,
        })
        wo = WorkOrder.objects.get()
        self.assertRedirects(resp, reverse("workorder_detail", args=[wo.pk]))
        self.eq.refresh_from_db()
        self.assertEqual(self.eq.status, Equipment.Status.DOWN)

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_fault_report_with_photo(self):
        buf = BytesIO()
        Image.new("RGB", (4, 4), "red").save(buf, "PNG")
        photo = SimpleUploadedFile("ariza.png", buf.getvalue(), content_type="image/png")
        self.client.force_login(self.operator)
        self.client.post(reverse("report_fault"), {
            "equipment": self.eq.pk, "title": "Kırık kapak", "description": "Koruma kapağı kırık",
            "production_impact": Impact.NONE, "photo": photo,
        })
        wo = WorkOrder.objects.get()
        self.assertTrue(wo.photo.name.endswith(".png"))
        self.assertContains(self.client.get(reverse("workorder_detail", args=[wo.pk])), wo.photo.url)

    def test_operator_cannot_assign_or_manage_equipment(self):
        wo = self.report()
        self.client.force_login(self.operator)
        resp = self.client.post(reverse("workorder_assign", args=[wo.pk]),
                                {"technician": self.tech.pk, "priority": P.HIGH})
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self.client.get(reverse("equipment_create")).status_code, 403)

    def test_supervisor_assigns_via_form(self):
        wo = self.report()
        self.client.force_login(self.sup)
        self.client.post(reverse("workorder_assign", args=[wo.pk]),
                         {"technician": self.tech.pk, "priority": P.HIGH})
        wo.refresh_from_db()
        self.assertEqual((wo.status, wo.assigned_to), (S.ASSIGNED, self.tech))


class SeedDemoTests(TestCase):
    def test_seed_demo_builds_consistent_data(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(User.objects.filter(role=User.Role.SUPERVISOR).count(), 1)
        self.assertEqual(Equipment.objects.get(code="CNC-01").status, Equipment.Status.DOWN)
        self.assertTrue(WorkOrder.objects.filter(reopen_count__gt=0).exists())
        self.assertTrue(services.overdue_work_orders().exists())
        self.assertTrue(services.repeated_failures().exists())
        for eq in Equipment.objects.all():
            self.assertEqual(services.refresh_equipment_status(eq), eq.status)
