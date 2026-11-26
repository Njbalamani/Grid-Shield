from django.contrib import admin

from apps.scada.models import SCADAEvent, SCADAImport


@admin.register(SCADAEvent)
class SCADAEventAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "event_id", "event_type", "severity", "asset", "source", "organization")
    list_filter = ("event_type", "severity", "source", "data_source", "organization")
    search_fields = ("event_id", "message", "asset__name", "asset__asset_id")
    date_hierarchy = "timestamp"
    readonly_fields = ("created_at",)


@admin.register(SCADAImport)
class SCADAImportAdmin(admin.ModelAdmin):
    list_display = ("created_at", "file_name", "status", "records_count", "anomalies_count", "organization")
    list_filter = ("status", "source_type", "organization")
    search_fields = ("file_name", "source_type")
    date_hierarchy = "created_at"
