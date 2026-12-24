from django.contrib import admin

from .models import Fault, FaultEvent


@admin.register(Fault)
class FaultAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "device", "priority", "status", "reported_by", "assigned_to")
    list_filter = ("status", "priority")
    search_fields = ("title", "device__code", "device__name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FaultEvent)
class FaultEventAdmin(admin.ModelAdmin):
    list_display = ("fault", "kind", "actor", "created_at")
    list_filter = ("kind",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
