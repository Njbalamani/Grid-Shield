from django.contrib import admin

from apps.reports.models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("created_at", "title", "kind", "format", "status", "generated_at", "organization", "created_by")
    list_filter = ("kind", "format", "status", "organization")
    search_fields = ("title", "kind", "created_by__username")
    date_hierarchy = "created_at"
