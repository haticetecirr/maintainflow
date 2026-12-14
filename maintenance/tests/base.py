"""Testlerin ortak verisi ve yardımcıları."""
from django.test import TestCase
from django.utils import timezone

from maintenance import services
from maintenance.models import Category, Equipment, User, WorkOrder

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
