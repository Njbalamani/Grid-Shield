from django.db import models


class NetworkEvent(models.Model):
    SOURCE_CHOICES = [("simulation", "Simulation"), ("import", "Import"), ("network_capture", "Network Capture")]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="network_events")
    source_asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="outgoing_network_events")
    destination_asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="incoming_network_events")
    protocol = models.CharField(max_length=32, db_index=True)
    source_port = models.PositiveIntegerField(null=True, blank=True)
    destination_port = models.PositiveIntegerField(null=True, blank=True)
    bytes_sent = models.PositiveBigIntegerField(default=0)
    bytes_received = models.PositiveBigIntegerField(default=0)
    duration_ms = models.FloatField(default=0)
    timestamp = models.DateTimeField(db_index=True)
    data_source = models.CharField(max_length=24, choices=SOURCE_CHOICES, default="simulation", db_index=True)
    raw_data = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["organization", "timestamp"]),
            models.Index(fields=["source_asset", "destination_asset", "timestamp"]),
            models.Index(fields=["protocol", "timestamp"]),
        ]
