from django.apps import AppConfig

class BorrowingsConfig(AppConfig):
        default_auto_field = "django.db.models.BigAutoField"
        name = "apps.borrowings"
        label = "borrowings"
        verbose_name = "Quản lý mượn trả thiết bị"