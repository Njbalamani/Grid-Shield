from django.utils import timezone

from apps.ai.ml import predict_event_risk
from apps.ai.models import AnomalyFinding, ThreatDetection

SEVERITY_WEIGHT = {"low": 20, "medium": 45, "high": 70, "critical": 90}
CATEGORY_BY_KIND = {
    "sensor": "sensor",
    "scada": "operational",
    "mqtt": "communication",
    "network": "reconnaissance",
    "device_health": "anomaly",
}


def create_anomaly_finding(
    organization,
    kind,
    severity,
    title,
    description="",
    asset=None,
    detector="rule_engine",
    score=0,
    evidence=None,
    recommendation="",
    detected_at=None,
):
    return AnomalyFinding.objects.create(
        organization=organization,
        asset=asset,
        kind=kind,
        severity=severity,
        title=title,
        description=description,
        detector=detector,
        score=float(score),
        evidence=evidence or {},
        recommendation=recommendation,
        detected_at=detected_at or timezone.now(),
    )


def run_anomaly_analysis(organization):
    from apps.mqtt.services import analyze_mqtt_activity
    from apps.network.services import analyze_network_events
    from apps.scada.services import analyze_scada_events
    from apps.sensors.services import analyze_sensor_anomalies

    return {
        "sensor": analyze_sensor_anomalies(organization),
        "scada": analyze_scada_events(organization),
        "mqtt": analyze_mqtt_activity(organization),
        "network": analyze_network_events(organization),
    }


def run_threat_detection(organization):
    findings = AnomalyFinding.objects.filter(organization=organization, status__in=["open", "investigating"])
    detections = []
    for finding in findings:
        if ThreatDetection.objects.filter(finding=finding, status__in=["open", "investigating"]).exists():
            continue
        features = {
            "hour": finding.detected_at.hour,
            "minute": finding.detected_at.minute,
            "severity_code": ["low", "medium", "high", "critical"].index(finding.severity),
            "value": finding.score,
            "topic_length": len(str(finding.evidence.get("topic", ""))),
            "payload_size": len(str(finding.evidence)),
            "byte_volume": float(finding.evidence.get("byte_volume", 0) or 0),
        }
        prediction = predict_event_risk(features)
        base_risk = SEVERITY_WEIGHT.get(finding.severity, 40)
        risk_score = min(100, int(round(base_risk * 0.65 + prediction["risk_score"] * 0.35)))
        detection = ThreatDetection.objects.create(
            organization=organization,
            finding=finding,
            asset=finding.asset,
            title=finding.title,
            category=CATEGORY_BY_KIND.get(finding.kind, "unknown"),
            risk_score=risk_score,
            confidence=prediction["confidence"],
            model_name=prediction["model_name"],
            features=prediction["features"],
            explanation=(
                f"{finding.description} Model confidence {prediction['confidence']:.2f}. "
                f"Evidence: {finding.evidence}"
            ),
            detected_at=finding.detected_at,
        )
        detections.append(detection)
        if risk_score >= 70:
            from apps.incidents.services import create_incident_from_finding

            create_incident_from_finding(finding, detection=detection)
    return detections
