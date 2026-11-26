from django.db import models


class AnomalyFinding(models.Model):
    KIND_CHOICES = [
        ("sensor", "Sensor Anomaly"),
        ("scada", "SCADA Event"),
        ("mqtt", "MQTT Activity"),
        ("network", "Network Activity"),
        ("device_health", "Device Health"),
    ]
    SEVERITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("critical", "Critical"),
    ]
    STATUS_CHOICES = [
        ("open", "Open"),
        ("investigating", "Investigating"),
        ("resolved", "Resolved"),
        ("false_positive", "False Positive"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="anomaly_findings")
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="anomaly_findings")
    kind = models.CharField(max_length=24, choices=KIND_CHOICES, db_index=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, default="medium", db_index=True)
    title = models.CharField(max_length=220)
    description = models.TextField(blank=True)
    detector = models.CharField(max_length=80, default="rule_engine")
    score = models.FloatField(default=0)
    evidence = models.JSONField(default=dict, blank=True)
    recommendation = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open", db_index=True)
    detected_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-detected_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["kind", "severity"]),
            models.Index(fields=["severity", "detected_at"]),
        ]


class ThreatDetection(models.Model):
    CATEGORY_CHOICES = [
        ("reconnaissance", "Reconnaissance"),
        ("anomaly", "Operational Anomaly"),
        ("communication", "Unexpected Communication"),
        ("sensor", "Sensor Behavior"),
        ("operational", "Operational Event"),
        ("unknown", "Unknown"),
    ]
    STATUS_CHOICES = [("open", "Open"), ("investigating", "Investigating"), ("resolved", "Resolved")]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="threat_detections")
    finding = models.ForeignKey(AnomalyFinding, on_delete=models.SET_NULL, null=True, blank=True, related_name="threat_detections")
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="threat_detections")
    title = models.CharField(max_length=220)
    category = models.CharField(max_length=24, choices=CATEGORY_CHOICES, default="unknown", db_index=True)
    risk_score = models.PositiveSmallIntegerField(default=0, db_index=True)
    confidence = models.FloatField(default=0)
    model_name = models.CharField(max_length=80, default="RandomForestClassifier")
    features = models.JSONField(default=dict, blank=True)
    explanation = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open", db_index=True)
    detected_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-detected_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["risk_score", "detected_at"]),
        ]


class ModelPerformance(models.Model):
    model_name = models.CharField(max_length=120)
    model_type = models.CharField(max_length=60)
    dataset_size = models.PositiveIntegerField(default=0)
    accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)
    trained_at = models.DateTimeField(auto_now_add=True, db_index=True)
    parameters = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-trained_at"]
        indexes = [models.Index(fields=["model_name", "trained_at"])]
