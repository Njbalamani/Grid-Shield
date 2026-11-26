from django.contrib import admin

from apps.incidents.models import IncidentAssignment, IncidentNote, SecurityIncident


@admin.register(SecurityIncident)
class SecurityIncidentAdmin(admin.ModelAdmin):
    list_display = ("created_at", "title", "severity", "status", "category", "asset", "organization", "resolved_at")
    list_filter = ("severity", "status", "category", "organization")
    search_fields = ("title", "description", "asset__name", "asset__asset_id")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "updated_at")


@admin.register(IncidentAssignment)
class IncidentAssignmentAdmin(admin.ModelAdmin):
    list_display = ("assigned_at", "incident", "assigned_to", "assigned_by", "active")
    list_filter = ("active",)
    search_fields = ("incident__title", "assigned_to__username", "assigned_by__username")
    date_hierarchy = "assigned_at"


@admin.register(IncidentNote)
class IncidentNoteAdmin(admin.ModelAdmin):
    list_display = ("created_at", "incident", "author")
    list_filter = ("author",)
    search_fields = ("incident__title", "note", "author__username")
    date_hierarchy = "created_at"
