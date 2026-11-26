from django.db import models


class MQTTMessage(models.Model):
    SOURCE_CHOICES = [("simulation", "Simulation"), ("mqtt_live", "MQTT Live"), ("import", "Import")]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="mqtt_messages")
    asset = models.ForeignKey("assets.IndustrialAsset", on_delete=models.SET_NULL, null=True, blank=True, related_name="mqtt_messages")
    topic = models.CharField(max_length=255, db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    payload_text = models.TextField(blank=True)
    qos = models.PositiveSmallIntegerField(default=0)
    retained = models.BooleanField(default=False)
    broker = models.CharField(max_length=180, blank=True)
    received_at = models.DateTimeField(db_index=True)
    data_source = models.CharField(max_length=24, choices=SOURCE_CHOICES, default="simulation", db_index=True)
    is_authorized = models.BooleanField(default=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-received_at"]
        indexes = [
            models.Index(fields=["organization", "received_at"]),
            models.Index(fields=["topic", "received_at"]),
            models.Index(fields=["asset", "received_at"]),
        ]


class MQTTTopicActivity(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="mqtt_topic_activity")
    topic = models.CharField(max_length=255)
    message_count = models.PositiveIntegerField(default=0)
    baseline_rate = models.FloatField(default=0)
    current_rate = models.FloatField(default=0)
    anomaly_score = models.FloatField(default=0)
    last_seen = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["topic"]
        constraints = [models.UniqueConstraint(fields=["organization", "topic"], name="gridshield_topic_activity_unique")]
        indexes = [models.Index(fields=["organization", "anomaly_score"])]


class MQTTSubscription(models.Model):
    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="mqtt_subscriptions")
    topic = models.CharField(max_length=255)
    enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["topic"]
        constraints = [models.UniqueConstraint(fields=["organization", "topic"], name="gridshield_mqtt_subscription_unique")]
