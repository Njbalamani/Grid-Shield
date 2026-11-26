from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.ai.services import create_anomaly_finding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.incidents.services import create_incident_from_finding

User = get_user_model()


class DashboardTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Dashboard Org", slug="dashboard-org")
        self.analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        self.asset = create_asset(
            self.organization,
            "Boiler PLC",
            "plc",
            asset_id="GS-PLC-DASH",
            zone="Line A",
            is_active=True,
            is_simulated=True,
            health_status="healthy",
        )
        self.finding = create_anomaly_finding(
            organization=self.organization,
            kind="sensor",
            severity="high",
            title="Dashboard sensor anomaly",
            asset=self.asset,
            score=80,
        )
        create_incident_from_finding(self.finding)

    def test_dashboard_statistics_come_from_database(self):
        self.client.force_login(self.analyst)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        context = response.context_data
        self.assertEqual(context["total_assets"], 1)
        self.assertEqual(context["active_simulated_devices"], 1)
        self.assertEqual(context["sensor_anomalies"], 1)
        self.assertEqual(context["critical_incidents"], 0)
        self.assertContains(response, "SIMULATION ENVIRONMENT")

    def test_health_endpoint_is_public_and_database_backed(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["assets"], 1)
        self.assertEqual(response.json()["open_findings"], 1)

    def test_protected_pages_require_login(self):
        response = self.client.get("/dashboard/assets/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])
