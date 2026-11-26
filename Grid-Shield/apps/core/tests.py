import json
from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.ai.services import create_anomaly_finding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.core.utils import sanitize
from apps.incidents.services import create_incident_from_finding
from apps.sensors.models import SensorReading
from apps.sensors.services import create_sensor_reading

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

    def test_audit_log_endpoint_requires_admin(self):
        create_asset(self.organization, "Sensor", "sensor", asset_id="GS-SEN-API")
        viewer = User.objects.create_user(username="viewer", password="Pass12345!", role="viewer", organization=self.organization)
        admin = User.objects.create_user(username="admin", password="Pass12345!", role="admin", organization=self.organization)
        client = APIClient()

        client.force_authenticate(viewer)
        self.assertEqual(client.get("/api/core/audit-logs/").status_code, 403)

        client.force_authenticate(admin)
        response = client.get("/api/core/audit-logs/")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data["count"], 1)

    def test_audit_log_endpoint_filters_by_content_type(self):
        create_asset(self.organization, "Sensor", "sensor", asset_id="GS-SEN-FILTER")
        admin = User.objects.create_user(username="admin", password="Pass12345!", role="admin", organization=self.organization)
        client = APIClient()
        client.force_authenticate(admin)

        response = client.get("/api/core/audit-logs/?content_type_label=assets.industrialasset&action=create")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data["count"], 1)
        for item in response.data["results"]:
            self.assertEqual(item["content_type_label"], "assets.industrialasset")
            self.assertEqual(item["action"], "create")

    def test_api_root_includes_core_endpoint(self):
        response = self.client.get("/api/")
        self.assertEqual(response.data["endpoints"]["core"], "/api/core/")

    def test_search_is_scoped_to_analyst_organization(self):
        other_organization = Organization.objects.create(name="Other Org", slug="other-org")
        create_asset(self.organization, "Boiler PLC", "plc", asset_id="GS-SEN-SEARCH")
        create_asset(other_organization, "Boiler Other", "plc", asset_id="GS-SEN-SEARCH-OTHER")
        analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        client = APIClient()
        client.force_authenticate(analyst)

        response = client.get(f"/api/search/?q=boiler&organization={other_organization.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["organization"], self.organization.name)
        names = [item["name"] for item in response.data["results"]["assets"]]
        self.assertIn("Boiler PLC", names)
        self.assertNotIn("Boiler Other", names)

    def test_admin_can_search_requested_organization(self):
        other_organization = Organization.objects.create(name="Other Org", slug="other-org")
        create_asset(self.organization, "Boiler PLC", "plc", asset_id="GS-SEN-ADMIN-SEARCH")
        create_asset(other_organization, "Boiler Other", "plc", asset_id="GS-SEN-ADMIN-SEARCH-OTHER")
        admin = User.objects.create_user(username="admin", password="Pass12345!", role="admin", organization=self.organization)
        client = APIClient()
        client.force_authenticate(admin)

        response = client.get(f"/api/search/?q=boiler&organization={other_organization.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["organization"], other_organization.name)
        names = [item["name"] for item in response.data["results"]["assets"]]
        self.assertIn("Boiler Other", names)
        self.assertNotIn("Boiler PLC", names)

    def test_search_rejects_short_queries(self):
        analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        client = APIClient()
        client.force_authenticate(analyst)
        response = client.get("/api/search/?q=x")
        self.assertEqual(response.status_code, 400)

    def test_openapi_schema_is_public_and_lists_search(self):
        response = self.client.get("/api/schema/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("openapi", response.data)
        self.assertIn("/api/search/", response.data["paths"])

    def test_prune_data_dry_run_and_confirmed_deletion(self):
        asset = create_asset(self.organization, "Retention Sensor", "sensor", asset_id="GS-RETENTION")
        old_reading = create_sensor_reading(
            self.organization,
            asset,
            "temperature",
            50,
            timestamp=timezone.now() - timedelta(days=40),
        )
        recent_reading = create_sensor_reading(self.organization, asset, "temperature", 51)

        preview = StringIO()
        call_command("prune_data", "--days", "30", "--dry-run", stdout=preview)
        self.assertEqual(json.loads(preview.getvalue())["counts"]["SensorReading"], 1)
        self.assertTrue(SensorReading.objects.filter(pk=old_reading.pk).exists())

        applied = StringIO()
        call_command("prune_data", "--days", "30", "--confirm", stdout=applied)
        self.assertFalse(SensorReading.objects.filter(pk=old_reading.pk).exists())
        self.assertTrue(SensorReading.objects.filter(pk=recent_reading.pk).exists())

    def test_prune_data_requires_confirmation_and_valid_window(self):
        with self.assertRaises(CommandError):
            call_command("prune_data", "--days", "30", stdout=StringIO())
        with self.assertRaises(CommandError):
            call_command("prune_data", "--days", "0", "--dry-run", stdout=StringIO())
