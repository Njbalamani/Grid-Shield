from django.contrib import admin

from apps.core.models import AuditLog, Organization


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "industry", "created_at", "updated_at")
    list_filter = ("industry",)
    search_fields = ("name", "slug", "industry")
    readonly_fields = ("created_at", "updated_at")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "action", "content_type_label", "object_id", "ip_address")
    list_filter = ("action", "content_type_label")
    search_fields = ("object_id", "content_type_label", "user__username")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
