from django.db import models
from django.urls import reverse
from django.utils import timezone


class Device(models.Model):
    class Category(models.TextChoices):
        POWER = "POWER", "Güç"
        NETWORK = "NETWORK", "Ağ"
        MEASUREMENT = "MEASUREMENT", "Ölçüm"
        PRODUCTION = "PRODUCTION", "Üretim"
        IT = "IT", "Bilişim"
        OTHER = "OTHER", "Diğer"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Aktif"
        OUT_OF_SERVICE = "OUT_OF_SERVICE", "Hizmet dışı"
        RETIRED = "RETIRED", "Kullanımdan kaldırıldı"

    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices)
    location = models.CharField(max_length=120)
    serial_number = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.name}"

    def save(self, *args, **kwargs):
        if self.code:
            self.code = self.code.upper()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("devices:detail", args=[self.pk])
