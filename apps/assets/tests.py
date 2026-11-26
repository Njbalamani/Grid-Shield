from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.ai.services import create_anomaly_finding
from apps.assets.models import DeviceGroup
from apps.assets.services import add_relationship, create_asset, create_device_group, health_summary, relationship_graph
from apps.core.models import Organization

User = get_user_model()


class AssetManagementTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Asset Org", slug="asset-org")
        self.analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        self.viewer = User.objects.create_user(username="viewer", password="Pass12345!", role="viewer", organization=self.organization)
        self.group = create_device_group(self.organization, "PLC Controllers", "plc", zone="Line A")
        self.asset_one = create_asset(self.organization, "Boiler PLC", "plc", asset_id="GS-PLC-001", device_group=self.group, zone="Line A", health_status="healthy")
        self.asset_two = create_asset(self.organization, "Line PLC", "plc", asset_id="GS-PLC-002", device_group=self.group, zone="Line A", health_status="critical")
        add_relationship(self.asset_one, self.asset_two, "linked_to", {"source": "test"})

    def test_asset_services_create_records(self):
        self.assertEqual(DeviceGroup.objects.count(), 1)
        self.assertEqual(health_summary(self.organization), {"healthy": 1, "critical": 1})

    def test_relationship_graph_returns_nodes_and_edges(self):
        graph = relationship_graph(self.organization)
        self.assertEqual(len(graph["nodes"]), 2)
        self.assertEqual(len(graph["edges"]), 1)
        self.assertEqual(graph["edges"][0]["type"], "linked_to")

    def test_summary_endpoint_uses_database_records(self):
        token, _ = Token.objects.get_or_create(user=self.viewer)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.get("/api/assets/assets/summary/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["active"], 2)

    def test_risk_endpoint_ranks_assets_by_active_signals(self):
        create_anomaly_finding(
            organization=self.organization,
            kind="scada",
            severity="critical",
            title="Critical PLC anomaly",
            asset=self.asset_one,
            score=95,
        )
        token, _ = Token.objects.get_or_create(user=self.viewer)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

        response = client.get("/api/assets/assets/risk/")
        self.assertEqual(response.status_code, 200)
        scores = {item["identifier"]: item["risk_score"] for item in response.data["assets"]}
        self.assertGreater(scores["GS-PLC-001"], scores["GS-PLC-002"])
        self.assertGreaterEqual(scores["GS-PLC-001"], 60)

    def test_viewer_cannot_create_asset(self):
        token, _ = Token.objects.get_or_create(user=self.viewer)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.post(
            "/api/assets/assets/",
            {
                "organization": self.organization.pk,
                "name": "Unauthorized PLC",
                "asset_id": "GS-PLC-999",
                "asset_type": "plc",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
