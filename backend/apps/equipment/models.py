from django.db import models


class EquipmentCategory(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)

    def __str__(self):
        return self.name


class Equipment(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Sẵn sàng"
        BORROWED = "BORROWED", "Đang được mượn"
        MAINTENANCE = "MAINTENANCE", "Đang bảo trì"
        BROKEN = "BROKEN", "Hỏng"

    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(EquipmentCategory, on_delete=models.PROTECT, related_name="equipment")
    lab = models.ForeignKey("laboratories.Lab", on_delete=models.PROTECT, related_name="equipment")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE, db_index=True)

    def __str__(self):
        return f"{self.code} - {self.name}"
