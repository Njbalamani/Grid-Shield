from django.db import models


class SecurityIncident(models.Model):
    SEVERITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    STATUS_CHOICES = [
        ("new", "New"),
        ("assigned", "Assigned"),
        ("investigating", "Investigating"),
        ("contained", "Contained"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="incidents")
    title = models.CharField(max_length=220)
    description = models.TextField(blank=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="medium", db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new", db_index=True)
    category = models.CharField(max_length=40, default="unknown", db_index=True)
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="incidents")
    finding = models.ForeignKey("ai.AnomalyFinding", on_delete=models.SET_NULL, null=True, blank=True, related_name="incidents")
    detection = models.ForeignKey("ai.ThreatDetection", on_delete=models.SET_NULL, null=True, blank=True, related_name="incidents")
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="created_incidents")
    recommendations = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["severity", "status"]),
        ]


class IncidentAssignment(models.Model):
    incident = models.ForeignKey(SecurityIncident, on_delete=models.CASCADE, related_name="assignments")
    assigned_to = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="incident_assignments")
    assigned_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_incidents")
    active = models.BooleanField(default=True, db_index=True)
    notes = models.TextField(blank=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-assigned_at"]
        indexes = [models.Index(fields=["incident", "active"])]


class IncidentNote(models.Model):
    incident = models.ForeignKey(SecurityIncident, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True)
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
