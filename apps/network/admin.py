from django.contrib import admin

from apps.network.models import NetworkEvent


@admin.register(NetworkEvent)
class NetworkEventAdmin(admin.ModelAdmin):
    list_display = (
        "timestamp",
        "protocol",
        "source_asset",
        "destination_asset",
        "source_port",
        "destination_port",
        "bytes_sent",
        "bytes_received",
        "data_source",
    )
    list_filter = ("protocol", "data_source", "organization")
    search_fields = ("source_asset__name", "destination_asset__name", "protocol")
    date_hierarchy = "timestamp"
