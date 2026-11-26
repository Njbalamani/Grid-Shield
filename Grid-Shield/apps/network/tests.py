from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.ai.models import AnomalyFinding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.network.services import analyze_network_events, create_network_event, ingest_network_event


class NetworkAnalysisTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Network Org", slug="network-org")
        self.source = create_asset(self.organization, "Line PLC", "plc", asset_id="GS-PLC-001", zone="Line A")
        self.destination = create_asset(self.organization, "Substation RTU", "rtu", asset_id="GS-RTU-001", zone="Substation")

    def test_ingest_resolves_assets(self):
        event = ingest_network_event(
            self.organization,
            {
                "timestamp": timezone.now().isoformat(),
                "source": "GS-PLC-001",
                "destination": "GS-RTU-001",
                "protocol": "modbus",
                "bytes_sent": 1200,
            },
        )
        self.assertEqual(event.source_asset, self.source)
        self.assertEqual(event.destination_asset, self.destination)

    def test_cross_zone_communication_creates_finding(self):
        now = timezone.now()
        for index in range(8):
            create_network_event(
                organization=self.organization,
                protocol="modbus",
                timestamp=now - timedelta(minutes=8 - index),
                source_asset=self.source,
                destination_asset=self.destination,
                bytes_sent=900000 + index,
                bytes_received=2000,
            )
        findings = analyze_network_events(self.organization)
        self.assertTrue(any("Unexpected cross-zone communication" in finding.title for finding in findings))
        finding = AnomalyFinding.objects.filter(kind="network").first()
        self.assertIn("destination_zone", finding.evidence)
