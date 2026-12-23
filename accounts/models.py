from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        MANAGER = "MANAGER", "Yönetici"
        TECHNICIAN = "TECHNICIAN", "Teknisyen"
        STAFF = "STAFF", "Personel"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STAFF)
    is_demo = models.BooleanField(default=False)

    @property
    def is_manager(self):
        return self.is_superuser or self.role == self.Role.MANAGER

    @property
    def is_technician(self):
        return self.role == self.Role.TECHNICIAN
