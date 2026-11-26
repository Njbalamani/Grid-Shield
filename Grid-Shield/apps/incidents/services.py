from django.utils import timezone

from apps.incidents.models import IncidentAssignment, IncidentNote, SecurityIncident

RECOMMENDATIONS = {
    "sensor": "Validate the sensor reading against redundant measurements, inspect calibration status, and review nearby operational events.",
    "scada": "Review operator actions, verify change authorization, and compare the event against the approved maintenance window.",
    "mqtt": "Check broker ACLs, identify the publisher, and confirm the topic is included in the authorized monitoring allow-list.",
    "network": "Verify the device relationship, inspect segmentation rules, and confirm the communication volume against the baseline.",
    "device_health": "Inspect device diagnostics and determine whether maintenance or isolation is required.",
}


def response_recommendations(kind, severity):
    base = RECOMMENDATIONS.get(kind, "Collect supporting evidence and validate the finding with an industrial operations owner.")
    escalation = " Escalate immediately to the OT response lead." if severity in {"high", "critical"} else ""
    return base + escalation


def create_incident(organization, title, description="", severity="medium", category="unknown", asset=None, created_by=None, recommendations_text=""):
    return SecurityIncident.objects.create(
        organization=organization,
        title=title,
        description=description,
        severity=severity,
        category=category,
        asset=asset,
        created_by=created_by,
        recommendations=recommendations_text or response_recommendations(category, severity),
    )


def create_incident_from_finding(finding, created_by=None, detection=None):
    existing = SecurityIncident.objects.filter(
        organization=finding.organization,
        finding=finding,
        status__in=["new", "assigned", "investigating", "contained"],
    ).first()
    if existing:
        return existing
    severity = "critical" if finding.severity == "critical" else "high" if finding.severity == "high" else "medium"
    return SecurityIncident.objects.create(
        organization=finding.organization,
        title=f"Incident: {finding.title}",
        description=finding.description,
        severity=severity,
        category=finding.kind,
        asset=finding.asset,
        finding=finding,
        detection=detection,
        created_by=created_by,
        recommendations=response_recommendations(finding.kind, finding.severity),
    )


def assign_incident(incident, assigned_to, assigned_by=None, notes=""):
    IncidentAssignment.objects.filter(incident=incident, active=True).update(active=False)
    assignment = IncidentAssignment.objects.create(
        incident=incident,
        assigned_to=assigned_to,
        assigned_by=assigned_by,
        notes=notes,
    )
    incident.status = "assigned"
    incident.save(update_fields=["status", "updated_at"])
    return assignment


def add_incident_note(incident, author, note):
    return IncidentNote.objects.create(incident=incident, author=author, note=note)


def resolve_incident(incident, user=None):
    now = timezone.now()
    IncidentAssignment.objects.filter(incident=incident, active=True).update(active=False)
    incident.status = "resolved"
    incident.resolved_at = now
    incident.save(update_fields=["status", "resolved_at", "updated_at"])
    if user:
        add_incident_note(incident, user, "Incident resolved through GridShield workflow.")
    return incident
