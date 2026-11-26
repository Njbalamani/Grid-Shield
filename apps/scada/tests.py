from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.ai.models import AnomalyFinding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.scada.models import SCADAEvent, SCADAImport
from apps.scada.services import ingest_scada_text, parse_scada_text

User = get_user_model()


class SCADATests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="SCADA Org", slug="scada-org")
        self.user = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        self.asset = create_asset(self.organization, "Boiler PLC", "plc", asset_id="GS-PLC-001")

    def test_parser_handles_plain_log_lines(self):
        text = "2026-11-25T08:15:00Z GS-PLC-001 alarm CRITICAL 91.2 high temperature"
        records = parse_scada_text(text)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["event_type"], "alarm")
        self.assertEqual(records[0]["severity"], "CRITICAL")

    def test_parser_handles_csv(self):
        text = "timestamp,asset_id,event_type,severity,value,message\n2026-11-25T08:20:00Z,GS-PLC-001,setpoint_change,warning,60,changed"
        records = parse_scada_text(text)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["event_type"], "setpoint_change")

    def test_ingest_creates_events_import_and_findings(self):
        timestamp = timezone.now().strftime("%Y-%m-%dT%H:%M:%SZ")
        text = f"{timestamp} GS-PLC-001 alarm CRITICAL 91.2 high temperature"
        result = ingest_scada_text(self.organization, text, "sample.log", self.user, "scada_log")
        self.assertEqual(result["records"], 1)
        self.assertEqual(SCADAEvent.objects.count(), 1)
        self.assertEqual(SCADAImport.objects.count(), 1)
        self.assertTrue(AnomalyFinding.objects.filter(kind="scada").exists())
