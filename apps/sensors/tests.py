from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.ai.models import AnomalyFinding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.sensors.services import analyze_sensor_anomalies, create_sensor_reading, generate_simulated_readings

User = get_user_model()


class SensorAnomalyTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Sensor Org", slug="sensor-org")
        self.asset = create_asset(self.organization, "Temperature Sensor", "sensor", asset_id="GS-SEN-001")
        self.analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)

    def test_simulation_creates_database_readings(self):
        count = generate_simulated_readings(self.organization, asset=self.asset, hours=2, interval_minutes=15, include_anomaly=False)
        self.assertEqual(count, 56)
        self.assertEqual(self.asset.sensor_readings.count(), 56)
        self.assertTrue(all(reading.is_simulated for reading in self.asset.sensor_readings.all()))

    def test_isolation_forest_detects_injected_anomaly(self):
        now = timezone.now()
        for index in range(10):
            create_sensor_reading(
                organization=self.organization,
                asset=self.asset,
                metric="temperature",
                value=62 + (index % 3),
                timestamp=now - timedelta(minutes=30 - index * 2),
            )
        create_sensor_reading(
            organization=self.organization,
            asset=self.asset,
            metric="temperature",
            value=900,
            timestamp=now,
        )
        findings = analyze_sensor_anomalies(self.organization, asset=self.asset)
        self.assertGreaterEqual(len(findings), 1)
        finding = findings[0]
        self.assertEqual(finding.kind, "sensor")
        self.assertIn("reasons", finding.evidence)

    def test_simulate_endpoint_requires_analyst(self):
        token, _ = Token.objects.get_or_create(user=self.analyst)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.post("/api/sensors/simulate/", {"hours": 1, "interval_minutes": 30}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["mode"], "simulation")
