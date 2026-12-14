"""Entegrasyon testleri: yönetim komutları (generate_maintenance, seed_demo)."""
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from maintenance import services
from maintenance.models import Equipment, User, WorkOrder

from .base import BaseTestCase


class GenerateMaintenanceCommandTests(BaseTestCase):
    def test_management_command(self):
        Equipment.objects.filter(pk=self.eq.pk).update(next_service_date=timezone.localdate())
        call_command("generate_maintenance", stdout=StringIO())
        self.assertEqual(self.eq.work_orders.filter(kind=WorkOrder.Kind.PREVENTIVE).count(), 1)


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

    def test_seed_demo_refuses_non_empty_database(self):
        from django.core.management.base import CommandError

        User.objects.create_user("var", password="x")
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
