from django.db import models


class SensorReading(models.Model):
    METRIC_CHOICES = [
        ("temperature", "Temperature"),
        ("pressure", "Pressure"),
        ("voltage", "Voltage"),
        ("current", "Current"),
        ("vibration", "Vibration"),
        ("flow", "Flow"),
        ("humidity", "Humidity"),
    ]
    SOURCE_CHOICES = [
        ("simulation", "Simulation"),
        ("mqtt_live", "MQTT Live"),
        ("import", "Import"),
        ("manual", "Manual"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="sensor_readings")
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.CASCADE, related_name="sensor_readings")
    metric = models.CharField(max_length=24, choices=METRIC_CHOICES, db_index=True)
    value = models.FloatField()
    unit = models.CharField(max_length=24, default="")
    timestamp = models.DateTimeField(db_index=True)
    data_source = models.CharField(max_length=24, choices=SOURCE_CHOICES, default="simulation", db_index=True)
    is_simulated = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["organization", "timestamp"]),
            models.Index(fields=["asset", "metric", "timestamp"]),
            models.Index(fields=["metric", "timestamp"]),
        ]
