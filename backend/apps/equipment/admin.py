from django.contrib import admin
from .models import Equipment, EquipmentCategory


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
