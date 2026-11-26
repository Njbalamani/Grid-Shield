from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.ai.services import create_anomaly_finding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.core.utils import sanitize
from apps.incidents.services import create_incident_from_finding

User = get_user_model()


class CoreTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Core Org", slug="core-org")

    def test_sanitize_redacts_sensitive_values(self):
        result = sanitize({"username": "analyst", "password": "secret", "nested": {"token": "abc"}})
        self.assertEqual(result["username"], "analyst")
        self.assertEqual(result["password"], "***REDACTED***")
        self.assertEqual(result["nested"]["token"], "***REDACTED***")

    def test_sanitize_serializes_datetime_values(self):
        timestamp = timezone.now()
        result = sanitize({"timestamp": timestamp, "nested": [timestamp]})
        self.assertEqual(result["timestamp"], timestamp.isoformat())
        self.assertEqual(result["nested"], [timestamp.isoformat()])

    def test_api_root_lists_endpoint_groups(self):
        response = self.client.get("/api/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("assets", response.data["endpoints"])
        self.assertEqual(response.data["endpoints"]["assets"], "/api/assets/")

    def test_audit_signal_records_asset_creation(self):
        create_asset(self.organization, "Sensor", "sensor", asset_id="GS-SEN-CORE")
        from apps.core.models import AuditLog

        log = AuditLog.objects.filter(content_type_label="assets.industrialasset", action="create").first()
        self.assertIsNotNone(log)
        self.assertEqual(log.details["asset_id"], "GS-SEN-CORE")

    def test_critical_finding_creates_incident(self):
        finding = create_anomaly_finding(
            organization=self.organization,
            kind="network",
            severity="critical",
            title="Critical network finding",
            score=99,
        )
        incident = create_incident_from_finding(finding)
        self.assertEqual(incident.severity, "critical")
        self.assertEqual(incident.status, "new")
