"""Entegrasyon testleri: URL -> view -> form -> servis -> veritabanı -> şablon zinciri.
İstekler Django test istemcisiyle gerçek HTTP akışı gibi gönderilir."""
import tempfile
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image

from maintenance import services
from maintenance.models import Equipment, WorkOrder

from .base import BaseTestCase, Impact, P, S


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


class AuthorizationViewTests(BaseTestCase):
    """Yetkisiz roller arayüzü atlayıp doğrudan istek gönderse bile işlem yapılamaz."""

    def post(self, user, name, wo, data=None):
        self.client.force_login(user)
        return self.client.post(reverse(name, args=[wo.pk]), data or {})

    def test_role_matrix_for_actions(self):
        wo = self.full_cycle_to_completed(self.report())
        denied = [
            (self.tech, "workorder_close"), (self.operator, "workorder_close"),
            (self.tech, "workorder_reopen"), (self.operator, "workorder_priority"),
            (self.operator, "workorder_start"), (self.sup, "workorder_start"),
            (self.operator, "workorder_report"), (self.sup, "workorder_add_part"),
        ]
        for user, name in denied:
            self.assertEqual(self.post(user, name, wo, {"note": "x"}).status_code, 403, f"{user} {name}")
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.COMPLETED)

    def test_technician_cannot_work_on_someone_elses_order(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        self.assertEqual(self.post(self.tech2, "workorder_start", wo).status_code, 403)
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.ASSIGNED)

    def test_technician_cannot_report_fault_or_edit_equipment(self):
        self.client.force_login(self.tech)
        self.assertEqual(self.client.get(reverse("report_fault")).status_code, 403)
        self.assertEqual(self.client.get(reverse("equipment_edit", args=[self.eq.pk])).status_code, 403)

    def test_actions_require_post(self):
        wo = self.report()
        self.client.force_login(self.sup)
        self.assertEqual(self.client.get(reverse("workorder_close", args=[wo.pk])).status_code, 405)

    def test_csrf_token_is_required(self):
        from django.test import Client

        wo = self.report()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.sup)
        resp = client.post(reverse("workorder_close", args=[wo.pk]), {"note": "Mükerrer"})
        self.assertEqual(resp.status_code, 403)
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.OPEN)

    def test_anonymous_post_redirects_to_login(self):
        wo = self.report()
        resp = self.client.post(reverse("workorder_close", args=[wo.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])


class InvalidInputViewTests(BaseTestCase):
    def test_invalid_transition_shows_error_and_keeps_status(self):
        wo = services.assign(self.sup, self.report(), self.tech, P.LOW)
        self.client.force_login(self.sup)
        resp = self.client.post(reverse("workorder_close", args=[wo.pk]), {"note": ""}, follow=True)
        self.assertContains(resp, "durumundan")
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.ASSIGNED)

    def test_assign_form_errors_are_shown(self):
        wo = self.report()
        self.client.force_login(self.sup)
        resp = self.client.post(reverse("workorder_assign", args=[wo.pk]), {"priority": P.HIGH}, follow=True)
        self.assertContains(resp, "alan zorunludur")
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.OPEN)

    def test_completion_without_report_fields_is_rejected(self):
        wo = services.start_work(self.tech, services.assign(self.sup, self.report(), self.tech, P.LOW))
        self.client.force_login(self.tech)
        self.client.post(reverse("workorder_report", args=[wo.pk]), {
            "action": "complete", "findings": "Bulgu", "actions_taken": "", "completion_notes": "",
        })
        wo.refresh_from_db()
        self.assertEqual(wo.status, S.IN_PROGRESS)

    def test_invalid_photo_is_rejected_by_view(self):
        self.client.force_login(self.operator)
        resp = self.client.post(reverse("report_fault"), {
            "equipment": self.eq.pk, "title": "x", "description": "y", "production_impact": Impact.NONE,
            "photo": SimpleUploadedFile("a.png", b"not an image"),
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(WorkOrder.objects.exists())

    def test_unknown_work_order_returns_404(self):
        self.client.force_login(self.sup)
        self.assertEqual(self.client.get(reverse("workorder_detail", args=[999])).status_code, 404)


class EndToEndWorkflowTests(BaseTestCase):
    """Arıza bildiriminden kapanışa kadar tüm akış, yalnızca HTTP istekleriyle."""

    def test_fault_to_closure_over_http(self):
        c = self.client
        c.force_login(self.operator)
        c.post(reverse("report_fault"), {"equipment": self.eq.pk, "title": "Motor durdu",
                                         "description": "Alarm 751", "production_impact": Impact.STOPPED})
        wo = WorkOrder.objects.get()
        self.eq.refresh_from_db()
        self.assertEqual(self.eq.status, Equipment.Status.DOWN)

        c.force_login(self.sup)
        c.post(reverse("workorder_assign", args=[wo.pk]), {"technician": self.tech.pk, "priority": P.URGENT})

        c.force_login(self.tech)
        self.assertContains(c.get(reverse("notifications")), wo.number)
        c.post(reverse("workorder_start", args=[wo.pk]))
        c.post(reverse("workorder_add_part", args=[wo.pk]), {"name": "Enkoder kablosu", "quantity": 1})
        c.post(reverse("workorder_report", args=[wo.pk]), {
            "action": "complete", "findings": "Kablo kopuk", "actions_taken": "Kablo değişti",
            "completion_notes": "Test edildi",
        })

        c.force_login(self.sup)
        c.post(reverse("workorder_close", args=[wo.pk]), {"note": ""})

        wo.refresh_from_db()
        self.eq.refresh_from_db()
        self.assertEqual(wo.status, S.CLOSED)
        self.assertEqual(wo.parts.get().name, "Enkoder kablosu")
        self.assertEqual(self.eq.status, Equipment.Status.OPERATIONAL)
        self.assertEqual(
            list(wo.history.values_list("to_status", flat=True)),
            [S.OPEN, S.ASSIGNED, S.IN_PROGRESS, S.COMPLETED, S.CLOSED],
        )


class StakeholderRequirementViewTests(BaseTestCase):
    """Paydaş gereksinimleri SR-15, SR-22, SR-23: ekranın içeriği de doğrulanır."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.operator)

    def test_equipment_detail_shows_open_work_and_repair_history_with_parts(self):
        done = self.full_cycle_to_completed(self.report())
        repaired = services.start_work(self.tech, services.assign(self.sup, self.report(), self.tech, P.LOW))
        services.add_part(self.tech, repaired, "Rulman 6204", 2)
        services.complete(self.tech, repaired, "Aşınma", "Rulman değişti", "Test edildi")
        services.close(self.sup, repaired)
        open_wo = self.report()

        resp = self.client.get(reverse("equipment_detail", args=[self.eq.pk]))
        self.assertEqual([o.pk for o in resp.context["active_orders"]], [open_wo.pk])
        self.assertCountEqual([o.pk for o in resp.context["history"]], [done.pk, repaired.pk])
        self.assertEqual(resp.context["failure_count"], 3)
        self.assertContains(resp, "Rulman 6204 ×2")
        self.assertContains(resp, open_wo.number)

    def test_equipment_list_shows_active_work_order_count(self):
        self.report()
        self.full_cycle_to_completed(self.report())
        other = Equipment.objects.create(
            code="PRS-01", name="Pres", category=self.category, location="Hol B", service_interval_days=30,
        )
        resp = self.client.get(reverse("equipment_list"))
        counts = {eq.code: eq.active_count for eq in resp.context["items"]}
        self.assertEqual(counts, {"CNC-01": 1, other.code: 0})

    def test_fault_report_is_one_short_form_with_optional_photo(self):
        resp = self.client.get(reverse("report_fault"), {"equipment": self.eq.pk})
        form = resp.context["form"]
        self.assertEqual(list(form.fields), ["equipment", "title", "description", "production_impact", "photo"])
        self.assertEqual({n for n, f in form.fields.items() if f.required},
                         {"equipment", "title", "description", "production_impact"})
        self.assertEqual(str(form.initial["equipment"]), str(self.eq.pk))
        self.assertContains(resp, 'accept="image/jpeg,image/png"')
