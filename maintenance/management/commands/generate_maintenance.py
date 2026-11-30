from django.core.management.base import BaseCommand

from maintenance.services import generate_due_maintenance


class Command(BaseCommand):
    help = "Bakım tarihi yaklaşan makineler için planlı bakım iş emri ve hatırlatma oluşturur."

    def handle(self, *args, **options):
        created = generate_due_maintenance()
        for wo in created:
            self.stdout.write(f"Oluşturuldu: {wo.number} {wo.equipment.code} (hedef {wo.due_date:%d.%m.%Y})")
        self.stdout.write(self.style.SUCCESS(f"{len(created)} planlı bakım görevi oluşturuldu."))
