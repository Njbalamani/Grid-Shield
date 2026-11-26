from apps.ai.models import AnomalyFinding, ThreatDetection
from apps.incidents.models import SecurityIncident

FINDING_WEIGHTS = {"low": 1, "medium": 2, "high": 4, "critical": 7}
INCIDENT_WEIGHTS = {"low": 2, "medium": 4, "high": 6, "critical": 9}
ACTIVE_FINDING_STATUSES = ["open", "investigating"]
ACTIVE_DETECTION_STATUSES = ["open", "investigating"]
ACTIVE_INCIDENT_STATUSES = ["new", "assigned", "investigating", "contained"]


def risk_level(score):
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def asset_risk(asset):
    findings = AnomalyFinding.objects.filter(asset=asset, status__in=ACTIVE_FINDING_STATUSES)
    detections = ThreatDetection.objects.filter(asset=asset, status__in=ACTIVE_DETECTION_STATUSES)
    incidents = SecurityIncident.objects.filter(asset=asset, status__in=ACTIVE_INCIDENT_STATUSES)

    finding_points = sum(FINDING_WEIGHTS.get(item.severity, 1) + min(item.score / 25, 4) for item in findings)
    detection_points = sum(1 + item.risk_score / 10 for item in detections)
    incident_points = sum(INCIDENT_WEIGHTS.get(item.severity, 2) for item in incidents)
    score = min(100, int(round((finding_points + detection_points + incident_points) * 6)))
    contributions = {
        "findings": round(finding_points * 6, 1),
        "detections": round(detection_points * 6, 1),
        "incidents": round(incident_points * 6, 1),
    }
    dominant = max(contributions, key=contributions.get)
    if contributions[dominant] <= 0:
        recommendation = "No active risk signals; continue routine monitoring."
    elif dominant == "incidents":
        recommendation = "Prioritize the active incident workflow and verify containment status."
    elif dominant == "detections":
        recommendation = "Review model features and corroborating telemetry before escalating."
    else:
        recommendation = "Review the open findings against the asset baseline and recent changes."

    return {
        "asset_id": asset.pk,
        "identifier": asset.asset_id,
        "name": asset.name,
        "zone": asset.zone,
        "health_status": asset.health_status,
        "risk_score": score,
        "risk_level": risk_level(score),
        "signal_counts": {
            "findings": findings.count(),
            "detections": detections.count(),
            "incidents": incidents.count(),
        },
        "contributions": contributions,
        "recommendation": recommendation,
    }
