from django.contrib import admin
from .models import Lab


@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "capacity")
    search_fields = ("code", "name")
