from django.contrib import admin
from .models import Lab
from .booking_models import LabBooking


@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "capacity")
    search_fields = ("code", "name")


@admin.register(LabBooking)
class LabBookingAdmin(admin.ModelAdmin):
    list_display = ("title", "lab", "requester", "start_at", "end_at", "status")
    list_filter = ("status", "lab", "start_at")
    search_fields = ("title", "requester__username", "lab__name")
    list_select_related = ("lab", "requester", "reviewed_by")
