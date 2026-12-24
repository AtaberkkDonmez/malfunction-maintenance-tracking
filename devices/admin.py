from django.contrib import admin

from .models import Device


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "status", "location")
    list_filter = ("category", "status")
    search_fields = ("code", "name", "location", "serial_number")
