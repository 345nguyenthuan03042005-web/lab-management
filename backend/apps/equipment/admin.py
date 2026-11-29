from django.contrib import admin
from .models import Equipment, EquipmentCategory
from .maintenance_models import MaintenanceRecord


@admin.register(EquipmentCategory)
class EquipmentCategoryAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "lab", "status")
    list_filter = ("status", "category", "lab")
    search_fields = ("code", "name")
    list_select_related = ("category", "lab")


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ("equipment", "kind", "status", "scheduled_for", "next_due_date", "created_by")
    list_filter = ("kind", "status", "scheduled_for")
    search_fields = ("equipment__code", "equipment__name", "description")
    list_select_related = ("equipment", "created_by", "completed_by")
