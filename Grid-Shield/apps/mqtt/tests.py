from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.ai.models import AnomalyFinding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.mqtt.services import ingest_mqtt_message, is_topic_authorized, validate_payload


class MQTTMonitoringTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="MQTT Org", slug="mqtt-org")
        self.asset = create_asset(self.organization, "MQTT Gateway", "gateway", asset_id="GS-GW-001")
        self.topic = "gridshield/GS-GW-001/telemetry"

    def test_topic_allow_list(self):
        self.assertTrue(is_topic_authorized(self.topic, self.organization))
        self.assertFalse(is_topic_authorized("plant/plc01/control", self.organization))

    def test_payload_validation(self):
        with self.assertRaises(ValueError):
            validate_payload("not-json")
        with self.assertRaises(ValueError):
            validate_payload({"unrecognized": True})
        self.assertEqual(validate_payload({"asset_id": self.asset.asset_id, "value": 42})["value"], 42)

    def test_unauthorized_topic_creates_finding(self):
        ingest_mqtt_message(
            organization=self.organization,
            topic="plant/plc01/control",
            payload={"status": "on"},
            received_at=timezone.now(),
        )
        self.assertTrue(AnomalyFinding.objects.filter(kind="mqtt", title__contains="Unauthorized").exists())

    def test_frequency_baseline_detects_burst(self):
        now = timezone.now()
        for index in range(20):
            ingest_mqtt_message(
                organization=self.organization,
                topic=self.topic,
                payload={"asset_id": self.asset.asset_id, "metric": "temperature", "value": 62 + index},
                received_at=now - timedelta(seconds=20 - index),
            )
        self.assertTrue(AnomalyFinding.objects.filter(kind="mqtt", title__contains="Abnormal MQTT message frequency").exists())
