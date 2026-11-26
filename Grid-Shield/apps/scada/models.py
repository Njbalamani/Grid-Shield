from django.db import models


class SCADAEvent(models.Model):
    EVENT_TYPE_CHOICES = [
        ("startup", "Startup"),
        ("shutdown", "Shutdown"),
        ("alarm", "Alarm"),
        ("acknowledgement", "Acknowledgement"),
        ("setpoint_change", "Setpoint Change"),
        ("state_change", "State Change"),
        ("communication", "Communication"),
        ("maintenance", "Maintenance"),
        ("unknown", "Unknown"),
    ]
    SEVERITY_CHOICES = [
        ("info", "Info"),
        ("warning", "Warning"),
        ("critical", "Critical"),
    ]
    SOURCE_CHOICES = [
        ("simulation", "Simulation"),
        ("import", "Import"),
        ("scada_log", "SCADA Log"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="scada_events")
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="scada_events")
    event_id = models.CharField(max_length=120, blank=True, db_index=True)
    timestamp = models.DateTimeField(db_index=True)
    event_type = models.CharField(max_length=32, choices=EVENT_TYPE_CHOICES, default="unknown", db_index=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="info", db_index=True)
    value = models.FloatField(null=True, blank=True)
    message = models.TextField(blank=True)
    raw_data = models.TextField(blank=True)
    source = models.CharField(max_length=24, choices=SOURCE_CHOICES, default="simulation", db_index=True)
    data_source = models.CharField(max_length=24, default="simulation", db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["organization", "timestamp"]),
            models.Index(fields=["asset", "timestamp"]),
            models.Index(fields=["event_type", "severity"]),
        ]


class SCADAImport(models.Model):
    STATUS_CHOICES = [("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="scada_imports")
    file_name = models.CharField(max_length=255)
    source_type = models.CharField(max_length=40, default="text")
    imported_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)
    records_count = models.PositiveIntegerField(default=0)
    anomalies_count = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
