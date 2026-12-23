from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User

UserAdmin.fieldsets += (("Rol", {"fields": ("role", "is_demo")}),)
UserAdmin.add_fieldsets += (("Rol", {"fields": ("role", "is_demo")}),)
UserAdmin.list_display += ("role", "is_demo")
UserAdmin.list_filter += ("role", "is_demo")

admin.site.register(User, UserAdmin)
