from django.db import models


class Report(models.Model):
    KIND_CHOICES = [
        ("overview", "Overview"),
        ("inventory", "Inventory"),
        ("scada", "SCADA"),
        ("mqtt", "MQTT"),
        ("sensor", "Sensor"),
        ("network", "Network"),
        ("incident", "Incident"),
        ("ai_threats", "AI Threats"),
    ]
    FORMAT_CHOICES = [("json", "JSON"), ("csv", "CSV")]
    STATUS_CHOICES = [("pending", "Pending"), ("ready", "Ready"), ("failed", "Failed")]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="reports")
    title = models.CharField(max_length=220)
    kind = models.CharField(max_length=24, choices=KIND_CHOICES, db_index=True)
    format = models.CharField(max_length=8, choices=FORMAT_CHOICES, default="json")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending", db_index=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)
    content = models.TextField(blank=True)
    summary = models.JSONField(default=dict, blank=True)
    generated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "kind"])]
