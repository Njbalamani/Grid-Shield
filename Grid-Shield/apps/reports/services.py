import csv
import io
import json
from datetime import timedelta

from django.utils import timezone

from apps.ai.models import AnomalyFinding, ThreatDetection
from apps.assets.models import IndustrialAsset
from apps.incidents.models import SecurityIncident
from apps.mqtt.models import MQTTMessage
from apps.network.models import NetworkEvent
from apps.reports.models import Report
from apps.scada.models import SCADAEvent
from apps.sensors.models import SensorReading


def overview_payload(organization):
    return {
        "organization": organization.name,
        "generated_at": timezone.now().isoformat(),
        "assets": {
            "total": IndustrialAsset.objects.filter(organization=organization).count(),
            "active": IndustrialAsset.objects.filter(organization=organization, is_active=True).count(),
            "simulated": IndustrialAsset.objects.filter(organization=organization, is_simulated=True).count(),
        },
        "sensor_readings": SensorReading.objects.filter(organization=organization).count(),
        "scada_events": SCADAEvent.objects.filter(organization=organization).count(),
        "mqtt_messages": MQTTMessage.objects.filter(organization=organization).count(),
        "network_events": NetworkEvent.objects.filter(organization=organization).count(),
        "open_findings": AnomalyFinding.objects.filter(organization=organization, status__in=["open", "investigating"]).count(),
        "threat_detections": ThreatDetection.objects.filter(organization=organization).count(),
        "critical_incidents": SecurityIncident.objects.filter(
            organization=organization,
            severity="critical",
            status__in=["new", "assigned", "investigating", "contained"],
        ).count(),
    }


def build_payload(organization, kind):
    if kind == "overview":
        return overview_payload(organization)
    if kind == "inventory":
        return {
            "assets": list(
                IndustrialAsset.objects.filter(organization=organization).values(
                    "asset_id", "name", "asset_type", "zone", "protocol", "health_status", "is_active", "data_source"
                )
            )
        }
    if kind == "scada":
        return {
            "events": list(
                SCADAEvent.objects.filter(organization=organization, timestamp__gte=timezone.now() - timedelta(days=7)).values(
                    "event_id", "timestamp", "event_type", "severity", "value", "message"
                )[:1000]
            )
        }
    if kind == "mqtt":
        return {
            "messages": list(
                MQTTMessage.objects.filter(organization=organization).values(
                    "topic", "received_at", "is_authorized", "data_source", "payload"
                )[:1000]
            )
        }
    if kind == "sensor":
        return {
            "readings": list(
                SensorReading.objects.filter(organization=organization).values(
                    "timestamp", "metric", "value", "unit", "asset_id", "data_source"
                )[:1000]
            )
        }
    if kind == "network":
        return {
            "events": list(
                NetworkEvent.objects.filter(organization=organization).values(
                    "timestamp", "protocol", "source_port", "destination_port", "bytes_sent", "bytes_received", "source_asset_id", "destination_asset_id"
                )[:1000]
            )
        }
    if kind == "incident":
        return {
            "incidents": list(
                SecurityIncident.objects.filter(organization=organization).values(
                    "title", "severity", "status", "category", "created_at", "resolved_at"
                )[:1000]
            )
        }
    if kind == "ai_threats":
        return {
            "findings": list(
                AnomalyFinding.objects.filter(organization=organization).values(
                    "kind", "severity", "title", "score", "status", "detected_at"
                )[:1000]
            ),
            "detections": list(
                ThreatDetection.objects.filter(organization=organization).values(
                    "category", "risk_score", "confidence", "title", "detected_at"
                )[:1000]
            ),
        }
    return overview_payload(organization)


def to_csv(payload):
    output = io.StringIO()
    rows = []
    for key, value in payload.items():
        if isinstance(value, list):
            for item in value:
                rows.append({**item, "section": key})
        elif isinstance(value, dict):
            rows.append({"section": key, **value})
        else:
            rows.append({"section": key, "value": value})
    fieldnames = sorted({field for row in rows for field in row} | {"section", "value"})
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return output.getvalue()


def generate_report(organization, title, kind="overview", report_format="json", created_by=None):
    payload = build_payload(organization, kind)
    content = json.dumps(payload, indent=2, default=str) if report_format == "json" else to_csv(payload)
    report = Report.objects.create(
        organization=organization,
        title=title,
        kind=kind,
        format=report_format,
        status="ready",
        created_by=created_by,
        content=content,
        summary={"sections": list(payload), "bytes": len(content)},
        generated_at=timezone.now(),
    )
    return report
