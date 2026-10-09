from django.contrib import admin
from .models import Borrowing


@admin.register(Borrowing)
class BorrowingAdmin(admin.ModelAdmin):
    list_display = ("code", "borrower", "equipment", "borrow_date", "due_date", "status", "requested_at")
    list_filter = ("status", "borrow_date", "due_date")
    search_fields = ("code", "borrower__username", "borrower__email", "equipment__code", "equipment__name")
    readonly_fields = ("code", "requested_at", "created_at", "updated_at")
    list_select_related = ("borrower", "equipment", "approved_by")
    date_hierarchy = "requested_at"
