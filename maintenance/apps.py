from django.apps import AppConfig


class MaintenanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "maintenance"
    verbose_name = "Bakım Yönetimi"

    def ready(self):
        # Bildirim observer'ını work_order_event sinyaline abone eder.
        from . import notifications  # noqa: F401
