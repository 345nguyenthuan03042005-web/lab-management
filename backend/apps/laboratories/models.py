from django.db import models


class Lab(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    capacity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.name
