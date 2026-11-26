from django.contrib import admin

from apps.sensors.models import SensorReading


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "metric", "value", "unit", "asset", "data_source", "organization")
    list_filter = ("metric", "data_source", "is_simulated", "organization")
    search_fields = ("asset__name", "asset__asset_id", "metric", "unit")
    date_hierarchy = "timestamp"
