from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Category, Equipment, PartUsage, StatusChange, User, WorkOrder


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "first_name", "last_name", "role", "is_active")
    list_filter = ("role", "is_active")
    fieldsets = BaseUserAdmin.fieldsets + (("Rol", {"fields": ("role",)}),)
    add_fieldsets = BaseUserAdmin.add_fieldsets + (("Rol", {"fields": ("role", "first_name", "last_name")}),)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "location", "status", "next_service_date")
    list_filter = ("category", "status")
    search_fields = ("code", "name", "location")
    readonly_fields = ("status",)


class PartInline(admin.TabularInline):
    model = PartUsage
    extra = 0
    readonly_fields = ("name", "quantity", "added_by", "added_at")
    can_delete = False


class HistoryInline(admin.TabularInline):
    model = StatusChange
    extra = 0
    readonly_fields = ("from_status", "to_status", "changed_by", "changed_at", "note")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    """Yalnızca inceleme içindir; durum değişiklikleri uygulama ekranlarından yapılır."""

    list_display = ("number", "equipment", "kind", "status", "priority", "assigned_to", "due_date")
    list_filter = ("status", "kind", "priority")
    search_fields = ("title", "equipment__code")
    inlines = [PartInline, HistoryInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
