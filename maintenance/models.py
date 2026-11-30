"""MaintainFlow veri modeli.

İş kuralları (durum geçişleri, makine durumunun güncellenmesi, planlı bakım)
services.py içindedir. Modeller yalnızca veriyi ve basit hesaplamaları tutar.
"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        OPERATOR = "operator", "Operatör"
        TECHNICIAN = "technician", "Teknisyen"
        SUPERVISOR = "supervisor", "Süpervizör"

    role = models.CharField("Rol", max_length=20, choices=Role.choices, default=Role.OPERATOR)

    @property
    def is_operator(self):
        return self.role == self.Role.OPERATOR

    @property
    def is_technician(self):
        return self.role == self.Role.TECHNICIAN

    @property
    def is_supervisor(self):
        return self.role == self.Role.SUPERVISOR

    def __str__(self):
        return self.get_full_name() or self.username


class Category(models.Model):
    name = models.CharField("Ad", max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Ekipman kategorisi"
        verbose_name_plural = "Ekipman kategorileri"

    def __str__(self):
        return self.name


class Equipment(models.Model):
    class Status(models.TextChoices):
        OPERATIONAL = "operational", "Çalışıyor"
        UNDER_MAINTENANCE = "maintenance", "Bakımda"
        DOWN = "down", "Arızalı"

    code = models.CharField("Makine kodu", max_length=30, unique=True)
    name = models.CharField("Ad", max_length=120)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Kategori")
    location = models.CharField("Konum", max_length=120)
    service_interval_days = models.PositiveIntegerField("Bakım aralığı (gün)")
    last_service_date = models.DateField("Son bakım tarihi", null=True, blank=True)
    next_service_date = models.DateField("Sonraki bakım tarihi", null=True, blank=True)
    # Kullanıcı tarafından değiştirilmez; açık iş emirlerinden hesaplanır.
    status = models.CharField(
        "Durum", max_length=20, choices=Status.choices, default=Status.OPERATIONAL, editable=False
    )

    class Meta:
        ordering = ["code"]
        verbose_name = "Ekipman"
        verbose_name_plural = "Ekipmanlar"

    def __str__(self):
        return f"{self.code} - {self.name}"

    def clean(self):
        if self.service_interval_days is not None and self.service_interval_days < 1:
            raise ValidationError({"service_interval_days": "Bakım aralığı en az 1 gün olmalı."})

    def save(self, *args, **kwargs):
        if self.next_service_date is None and self.service_interval_days:
            base = self.last_service_date or timezone.localdate()
            self.next_service_date = base + timedelta(days=self.service_interval_days)
        super().save(*args, **kwargs)


class WorkOrder(models.Model):
    class Kind(models.TextChoices):
        CORRECTIVE = "corrective", "Arıza onarımı"
        PREVENTIVE = "preventive", "Planlı bakım"

    class Status(models.TextChoices):
        OPEN = "open", "Açık"
        ASSIGNED = "assigned", "Atandı"
        IN_PROGRESS = "in_progress", "Devam ediyor"
        COMPLETED = "completed", "Tamamlandı"
        CLOSED = "closed", "Kapatıldı"
        REOPENED = "reopened", "Yeniden açıldı"

    class Priority(models.IntegerChoices):
        # Küçük sayı = daha acil (sıralamada önce gelir)
        URGENT = 1, "Acil"
        HIGH = 2, "Yüksek"
        MEDIUM = 3, "Orta"
        LOW = 4, "Düşük"

    class Impact(models.TextChoices):
        NONE = "none", "Etkisi yok"
        REDUCED = "reduced", "Üretim yavaşladı / kalite düştü"
        STOPPED = "stopped", "Üretim durdu"

    # Makineyi kullanılamaz yapan, henüz bitmemiş işler bu durumlardadır.
    ACTIVE_STATUSES = (Status.OPEN, Status.ASSIGNED, Status.IN_PROGRESS, Status.REOPENED)

    # Önceliğe göre hedef tamamlanma süresi (gün)
    PRIORITY_DUE_DAYS = {Priority.URGENT: 1, Priority.HIGH: 3, Priority.MEDIUM: 7, Priority.LOW: 14}

    equipment = models.ForeignKey(
        Equipment, on_delete=models.PROTECT, related_name="work_orders", verbose_name="Ekipman"
    )
    kind = models.CharField("Tür", max_length=20, choices=Kind.choices, default=Kind.CORRECTIVE)
    title = models.CharField("Başlık", max_length=150)
    description = models.TextField("Açıklama")
    production_impact = models.CharField(
        "Üretime etkisi", max_length=20, choices=Impact.choices, default=Impact.NONE
    )
    photo = models.ImageField("Fotoğraf", upload_to="faults/%Y/%m/", blank=True)

    status = models.CharField("Durum", max_length=20, choices=Status.choices, default=Status.OPEN)
    priority = models.PositiveSmallIntegerField(
        "Öncelik", choices=Priority.choices, null=True, blank=True
    )
    due_date = models.DateField("Hedef tarih", null=True, blank=True)

    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_work_orders",
        verbose_name="Bildiren",
        null=True,
        blank=True,  # planlı bakımlar sistem tarafından açılır
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_work_orders",
        verbose_name="Teknisyen",
        null=True,
        blank=True,
    )

    findings = models.TextField("Muayene bulguları", blank=True)
    actions_taken = models.TextField("Yapılan işlemler", blank=True)
    completion_notes = models.TextField("Tamamlama notu", blank=True)

    reopen_count = models.PositiveIntegerField("Yeniden açılma sayısı", default=0)
    created_at = models.DateTimeField("Oluşturulma", auto_now_add=True)
    completed_at = models.DateTimeField("Tamamlanma", null=True, blank=True)
    closed_at = models.DateTimeField("Kapanış", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "İş emri"
        verbose_name_plural = "İş emirleri"

    def __str__(self):
        return f"{self.number} {self.title}"

    @property
    def number(self):
        return f"İE-{self.pk:05d}" if self.pk else "İE-yeni"

    @property
    def is_active(self):
        return self.status in self.ACTIVE_STATUSES

    @property
    def is_overdue(self):
        return self.is_active and self.due_date is not None and self.due_date < timezone.localdate()

    @property
    def is_urgent(self):
        """Makineyi 'Arızalı' yapan iş: üretimi durduran veya acil öncelikli onarım."""
        return self.kind == self.Kind.CORRECTIVE and (
            self.production_impact == self.Impact.STOPPED or self.priority == self.Priority.URGENT
        )


class PartUsage(models.Model):
    work_order = models.ForeignKey(
        WorkOrder, on_delete=models.CASCADE, related_name="parts", verbose_name="İş emri"
    )
    name = models.CharField("Parça", max_length=120)
    quantity = models.PositiveIntegerField("Adet", default=1)
    added_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at"]
        verbose_name = "Kullanılan parça"
        verbose_name_plural = "Kullanılan parçalar"

    def __str__(self):
        return f"{self.name} x{self.quantity}"


class StatusChange(models.Model):
    """İş emri geçmişi. Kayıtlar oluşturulduktan sonra değiştirilemez ve silinemez."""

    work_order = models.ForeignKey(
        WorkOrder, on_delete=models.PROTECT, related_name="history", verbose_name="İş emri"
    )
    from_status = models.CharField(
        "Önceki durum", max_length=20, choices=WorkOrder.Status.choices, blank=True
    )
    to_status = models.CharField("Yeni durum", max_length=20, choices=WorkOrder.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Değiştiren",
    )
    changed_at = models.DateTimeField("Zaman", default=timezone.now)
    note = models.TextField("Not", blank=True)

    class Meta:
        ordering = ["changed_at", "pk"]
        verbose_name = "Durum değişikliği"
        verbose_name_plural = "Durum geçmişi"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError("Durum geçmişi değiştirilemez.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Durum geçmişi silinemez.")

    @property
    def author_display(self):
        return str(self.changed_by) if self.changed_by else "Sistem"


class Notification(models.Model):
    """Kullanıcıya gösterilen hatırlatma / bildirim."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, null=True, blank=True)
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Bildirim"
        verbose_name_plural = "Bildirimler"

    def __str__(self):
        return self.message
