from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import User


@admin.register(User)
class GridShieldUserAdmin(UserAdmin):
    list_display = ("username", "email", "role", "organization", "is_staff", "is_active")
    list_filter = ("role", "organization", "is_staff", "is_active")
    search_fields = ("username", "email", "organization__name")
    ordering = ("username",)
    fieldsets = UserAdmin.fieldsets + (("GridShield profile", {"fields": ("role", "organization", "phone")}),)
