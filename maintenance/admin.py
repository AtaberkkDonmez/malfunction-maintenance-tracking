from django.contrib import admin

from .models import MaintenancePlan, MaintenanceRecord


@admin.register(MaintenancePlan)
class MaintenancePlanAdmin(admin.ModelAdmin):
    list_display = ("title", "device", "interval_days", "next_due_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "device__code", "device__name")


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ("plan", "performed_on", "performed_by")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
