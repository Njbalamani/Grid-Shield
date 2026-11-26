from datetime import timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncHour
from django.utils import timezone

from apps.ai.models import AnomalyFinding, ModelPerformance, ThreatDetection
from apps.assets.models import IndustrialAsset
from apps.assets.services import relationship_graph
from apps.core.utils import request_organization
from apps.incidents.models import SecurityIncident
from apps.mqtt.models import MQTTTopicActivity
from apps.network.models import NetworkEvent
from apps.reports.models import Report
from apps.scada.models import SCADAEvent
from apps.sensors.models import SensorReading


def get_dashboard_context(request):
    organization = request_organization(request)
    context = {
        "mode": "simulation",
        "total_assets": 0,
        "active_simulated_devices": 0,
        "sensor_anomalies": 0,
        "suspicious_communications": 0,
        "critical_incidents": 0,
        "device_health": [],
        "recent_alerts": [],
        "sensor_trend": [],
        "scada_timeline": [],
        "mqtt_topics": [],
        "findings_by_kind": [],
        "recent_incidents": [],
        "model_performance": [],
        "asset_graph": {"nodes": [], "edges": []},
        "organization_name": "No organization configured",
    }
    if not organization:
        return context

    now = timezone.now()
    assets = IndustrialAsset.objects.filter(organization=organization)
    findings = AnomalyFinding.objects.filter(organization=organization)
    open_statuses = ["open", "investigating"]

    context.update(
        {
            "organization_name": organization.name,
            "total_assets": assets.count(),
            "active_simulated_devices": assets.filter(is_active=True, is_simulated=True).count(),
            "sensor_anomalies": findings.filter(kind="sensor", status__in=open_statuses).count(),
            "suspicious_communications": findings.filter(kind__in=["mqtt", "network"], status__in=open_statuses).count(),
            "critical_incidents": SecurityIncident.objects.filter(
                organization=organization,
                severity="critical",
                status__in=["new", "assigned", "investigating", "contained"],
            ).count(),
            "device_health": list(assets.values("health_status").annotate(count=Count("id"))),
            "recent_alerts": list(
                findings.order_by("-detected_at").values("id", "kind", "severity", "title", "score", "detected_at")[:8]
            ),
            "sensor_trend": list(
                SensorReading.objects.filter(organization=organization, metric="temperature", timestamp__gte=now - timedelta(hours=24))
                .annotate(hour=TruncHour("timestamp"))
                .values("hour")
                .annotate(average=Avg("value"))
                .order_by("hour")
            ),
            "scada_timeline": list(
                SCADAEvent.objects.filter(organization=organization, timestamp__gte=now - timedelta(hours=24)).values(
                    "timestamp", "event_type", "severity", "message"
                )[:40]
            ),
            "mqtt_topics": list(
                MQTTTopicActivity.objects.filter(organization=organization).order_by("-anomaly_score").values(
                    "topic", "message_count", "current_rate", "anomaly_score"
                )[:6]
            ),
            "findings_by_kind": list(findings.values("kind").annotate(count=Count("id"))),
            "recent_incidents": list(
                SecurityIncident.objects.filter(organization=organization).order_by("-created_at").values(
                    "id", "title", "severity", "status", "created_at"
                )[:6]
            ),
            "model_performance": list(
                ModelPerformance.objects.all().order_by("-trained_at").values(
                    "model_name", "model_type", "accuracy", "f1_score", "trained_at"
                )[:4]
            ),
            "asset_graph": relationship_graph(organization),
            "threat_detections": ThreatDetection.objects.filter(organization=organization, status__in=["open", "investigating"]).count(),
            "network_events_24h": NetworkEvent.objects.filter(organization=organization, timestamp__gte=now - timedelta(hours=24)).count(),
            "reports": Report.objects.filter(organization=organization).count(),
        }
    )
    return context
