from collections import defaultdict
from datetime import timedelta

from django.utils import timezone

from apps.ai.models import AnomalyFinding, ThreatDetection
from apps.incidents.models import SecurityIncident

FINDING_WEIGHTS = {"low": 1, "medium": 2, "high": 4, "critical": 7}
INCIDENT_WEIGHTS = {"low": 2, "medium": 4, "high": 6, "critical": 9}


def severity_label(score):
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def recommendation_for(kinds):
    if "mqtt" in kinds or "communication" in kinds:
        return "Review broker ACLs, publisher identity and recent topic activity before any operational change."
    if "network" in kinds:
        return "Inspect source/destination flow records and compare against the approved device communication baseline."
    if "scada" in kinds:
        return "Compare SCADA event sequencing with the maintenance window and operator logs."
    return "Review correlated sensor evidence against the asset baseline before escalating."


def build_correlation_groups(organization, window_minutes=60, minimum_signals=2, limit=10):
    window_minutes = max(5, min(int(window_minutes), 1440))
    minimum_signals = max(2, min(int(minimum_signals), 10))
    limit = max(1, min(int(limit), 50))
    cutoff = timezone.now() - timedelta(minutes=window_minutes)
    grouped = defaultdict(list)

    findings = (
        AnomalyFinding.objects.filter(
            organization=organization,
            detected_at__gte=cutoff,
            status__in=["open", "investigating"],
        )
        .select_related("asset")
        .order_by("-detected_at")
    )
    for finding in findings:
        grouped[finding.asset_id or 0].append(
            {
                "source": "finding",
                "id": finding.pk,
                "title": finding.title,
                "kind": finding.kind,
                "severity": finding.severity,
                "weight": FINDING_WEIGHTS.get(finding.severity, 1) + min(finding.score / 25, 4),
                "timestamp": finding.detected_at,
                "asset_id": finding.asset_id,
                "asset_name": finding.asset.name if finding.asset_id else None,
            }
        )

    detections = (
        ThreatDetection.objects.filter(
            organization=organization,
            detected_at__gte=cutoff,
            status__in=["open", "investigating"],
        )
        .select_related("asset")
        .order_by("-detected_at")
    )
    for detection in detections:
        grouped[detection.asset_id or 0].append(
            {
                "source": "detection",
                "id": detection.pk,
                "title": detection.title,
                "kind": detection.category,
                "severity": severity_label(detection.risk_score),
                "weight": 1 + detection.risk_score / 10,
                "timestamp": detection.detected_at,
                "asset_id": detection.asset_id,
                "asset_name": detection.asset.name if detection.asset_id else None,
            }
        )

    incidents = (
        SecurityIncident.objects.filter(
            organization=organization,
            created_at__gte=cutoff,
            status__in=["new", "assigned", "investigating", "contained"],
        )
        .select_related("asset")
        .order_by("-created_at")
    )
    for incident in incidents:
        grouped[incident.asset_id or 0].append(
            {
                "source": "incident",
                "id": incident.pk,
                "title": incident.title,
                "kind": incident.category,
                "severity": incident.severity,
                "weight": INCIDENT_WEIGHTS.get(incident.severity, 2),
                "timestamp": incident.created_at,
                "asset_id": incident.asset_id,
                "asset_name": incident.asset.name if incident.asset_id else None,
            }
        )

    groups = []
    for signals in grouped.values():
        if len(signals) < minimum_signals:
            continue
        signals.sort(key=lambda item: item["timestamp"])
        span_minutes = (signals[-1]["timestamp"] - signals[0]["timestamp"]).total_seconds() / 60
        score = min(100, int(round(sum(item["weight"] for item in signals) * 6 + len(signals) * 2)))
        kinds = sorted({item["kind"] for item in signals})
        asset_name = next((item["asset_name"] for item in signals if item["asset_name"]), None)
        groups.append(
            {
                "asset_id": signals[0]["asset_id"],
                "asset_name": asset_name or "Unassigned signals",
                "correlation_score": score,
                "severity": severity_label(score),
                "signal_count": len(signals),
                "span_minutes": round(span_minutes, 1),
                "first_seen": signals[0]["timestamp"].isoformat(),
                "last_seen": signals[-1]["timestamp"].isoformat(),
                "kinds": kinds,
                "recommendation": recommendation_for(kinds),
                "signals": [
                    {
                        "source": item["source"],
                        "id": item["id"],
                        "title": item["title"],
                        "severity": item["severity"],
                        "timestamp": item["timestamp"].isoformat(),
                    }
                    for item in signals[:10]
                ],
            }
        )

    groups.sort(key=lambda item: (item["correlation_score"], item["signal_count"]), reverse=True)
    return groups[:limit]
