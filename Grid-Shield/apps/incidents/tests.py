from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.ai.services import create_anomaly_finding
from apps.assets.services import create_asset
from apps.core.models import Organization
from apps.incidents.models import IncidentAssignment, IncidentNote, SecurityIncident
from apps.incidents.services import add_incident_note, assign_incident, create_incident_from_finding, resolve_incident

User = get_user_model()


class IncidentManagementTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Incident Org", slug="incident-org")
        self.asset = create_asset(self.organization, "HMI", "hmi", asset_id="GS-HMI-001")
        self.analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        self.admin = User.objects.create_user(username="admin", password="Pass12345!", role="admin", organization=self.organization)
        self.finding = create_anomaly_finding(
            organization=self.organization,
            kind="mqtt",
            severity="critical",
            title="Unexpected broker topic",
            description="Unauthorized topic observed.",
            asset=self.asset,
            score=95,
        )

    def test_incident_created_from_finding(self):
        incident = create_incident_from_finding(self.finding, created_by=self.admin)
        self.assertEqual(incident.title, "Incident: Unexpected broker topic")
        self.assertEqual(incident.severity, "critical")
        self.assertIn("broker ACLs", incident.recommendations)

    def test_timeline_endpoint_collects_incident_evidence(self):
        incident = create_incident_from_finding(self.finding, created_by=self.admin)
        assign_incident(incident, self.analyst, assigned_by=self.admin, notes="Investigate publisher")
        add_incident_note(incident, self.analyst, "Topic was from an unregistered gateway.")
        client = APIClient()
        client.force_authenticate(self.analyst)

        response = client.get(f"/api/incidents/incidents/{incident.pk}/timeline/")
        self.assertEqual(response.status_code, 200)
        event_types = {item["type"] for item in response.data["events"]}
        self.assertIn("incident_created", event_types)
        self.assertIn("finding", event_types)
        self.assertIn("assignment", event_types)
        self.assertIn("note", event_types)

    def test_assignment_note_and_resolution_workflow(self):
        incident = create_incident_from_finding(self.finding, created_by=self.admin)
        assignment = assign_incident(incident, self.analyst, assigned_by=self.admin, notes="Investigate publisher")
        self.assertEqual(incident.status, "assigned")
        self.assertTrue(assignment.active)
        note = add_incident_note(incident, self.analyst, "Topic was from an unregistered gateway.")
        self.assertEqual(IncidentNote.objects.count(), 1)
        self.assertEqual(note.incident, incident)
        resolve_incident(incident, self.analyst)
        incident.refresh_from_db()
        self.assertEqual(incident.status, "resolved")
        self.assertIsNotNone(incident.resolved_at)
        self.assertFalse(IncidentAssignment.objects.filter(incident=incident, active=True).exists())
        self.assertEqual(SecurityIncident.objects.count(), 1)
