import csv
import json

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.ai.ml import train_event_classifier
from apps.ai.services import run_anomaly_analysis, run_threat_detection
from apps.assets.models import IndustrialAsset
from apps.assets.services import add_relationship, create_asset, create_device_group
from apps.core.middleware import suspend_audit
from apps.core.models import Organization
from apps.incidents.services import create_incident_from_finding
from apps.mqtt.services import ingest_mqtt_message
from apps.network.services import create_network_event
from apps.reports.services import generate_report
from apps.scada.models import SCADAEvent
from apps.sensors.services import create_sensor_reading

from apps.ai.models import AnomalyFinding, ThreatDetection
from apps.incidents.models import SecurityIncident
from apps.mqtt.models import MQTTMessage, MQTTTopicActivity
from apps.network.models import NetworkEvent
from apps.reports.models import Report
from apps.sensors.models import SensorReading

from dateutil.parser import isoparse

DATA_DIR = settings.BASE_DIR / "datasets"


def read_csv(name):
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_time(value):
    parsed = parse_datetime(value)
    if parsed is None:
        parsed = isoparse(value)
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


class Command(BaseCommand):
    help = "Seed GridShield with a deterministic simulated industrial environment."

    def add_arguments(self, parser):
        parser.add_argument("--slug", default="northwind-ops")
        parser.add_argument("--name", default="Northwind Industrial Operations")
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        with suspend_audit():
            return self.seed(*args, **options)

    def seed(self, *args, **options):
        organization, _ = Organization.objects.get_or_create(
            slug=options["slug"],
            defaults={"name": options["name"], "industry": "Industrial manufacturing and energy"},
        )
        if IndustrialAsset.objects.filter(organization=organization).exists() and not options["force"]:
            self.stdout.write(self.style.WARNING("Simulation data already exists. Use --force to rebuild it."))
            return

        self.stdout.write("Seeding: resetting previous simulation data")
        if options["force"]:
            SensorReading.objects.filter(organization=organization).delete()
            SCADAEvent.objects.filter(organization=organization).delete()
            MQTTMessage.objects.filter(organization=organization).delete()
            MQTTTopicActivity.objects.filter(organization=organization).delete()
            NetworkEvent.objects.filter(organization=organization).delete()
            AnomalyFinding.objects.filter(organization=organization).delete()
            ThreatDetection.objects.filter(organization=organization).delete()
            SecurityIncident.objects.filter(organization=organization).delete()
            Report.objects.filter(organization=organization).delete()

        self.stdout.write("Seeding: creating device groups")
        groups = {}
        for row in read_csv("assets.csv"):
            group_name = row["group_name"]
            if group_name not in groups:
                groups[group_name] = create_device_group(
                    organization=organization,
                    name=group_name,
                    category=row["group_category"],
                    zone=row["zone"],
                )

        self.stdout.write("Seeding: creating assets")
        assets = {}
        for row in read_csv("assets.csv"):
            asset = create_asset(
                organization=organization,
                name=row["name"],
                asset_type=row["asset_type"],
                asset_id=row["asset_id"],
                device_group=groups[row["group_name"]],
                vendor=row["vendor"],
                model=row["model"],
                firmware=row["firmware"],
                zone=row["zone"],
                protocol=row["protocol"],
                health_status=row["health_status"],
                is_active=row["is_active"] == "1",
                is_simulated=row["is_simulated"] == "1",
                data_source=row["data_source"],
                position_x=float(row["position_x"]),
                position_y=float(row["position_y"]),
                position_z=float(row["position_z"]),
                metadata={"dataset": "synthetic_industrial_environment_v1"},
            )
            assets[row["asset_id"]] = asset

        asset_ids = list(assets)
        for index, asset_id in enumerate(asset_ids[:-1]):
            add_relationship(assets[asset_id], assets[asset_ids[index + 1]], "linked_to", {"source": "synthetic_dataset"})

        self.stdout.write("Seeding: loading sensor readings")
        readings = 0
        for row in read_csv("sensor_readings.csv"):
            create_sensor_reading(
                organization=organization,
                asset=assets[row["asset_id"]],
                metric=row["metric"],
                value=float(row["value"]),
                timestamp=parse_time(row["timestamp"]),
                unit=row["unit"],
                data_source=row["data_source"],
                metadata={"dataset": "sensor_readings.csv"},
            )
            readings += 1

        self.stdout.write("Seeding: loading SCADA events")
        scada_count = 0
        for row in read_csv("scada_events.csv"):
            SCADAEvent.objects.update_or_create(
                organization=organization,
                event_id=row["event_id"],
                defaults={
                    "asset": assets.get(row["asset_id"]),
                    "timestamp": parse_time(row["timestamp"]),
                    "event_type": row["event_type"],
                    "severity": row["severity"],
                    "value": float(row["value"]),
                    "message": row["message"],
                    "source": row["source"],
                    "data_source": "simulation",
                    "raw_data": json.dumps(row),
                },
            )
            scada_count += 1

        self.stdout.write("Seeding: loading MQTT messages")
        mqtt_count = 0
        for row in read_csv("mqtt_messages.csv"):
            ingest_mqtt_message(
                organization=organization,
                topic=row["topic"],
                payload=json.loads(row["payload"]),
                asset=assets.get(row["asset_id"]),
                broker="simulated-broker",
                qos=int(row["qos"]),
                retained=row["retained"] == "1",
                received_at=parse_time(row["timestamp"]),
                data_source="simulation",
            )
            mqtt_count += 1

        self.stdout.write("Seeding: loading network events")
        network_count = 0
        for row in read_csv("network_events.csv"):
            create_network_event(
                organization=organization,
                protocol=row["protocol"],
                timestamp=parse_time(row["timestamp"]),
                source_asset=assets.get(row["source_asset"]),
                destination_asset=assets.get(row["destination_asset"]),
                source_port=int(row["source_port"]),
                destination_port=int(row["destination_port"]),
                bytes_sent=int(row["bytes_sent"]),
                bytes_received=int(row["bytes_received"]),
                duration_ms=float(row["duration_ms"]),
                data_source="simulation",
            )
            network_count += 1

        latest_reading = SensorReading.objects.filter(organization=organization).order_by("-timestamp").first()
        if latest_reading:
            IndustrialAsset.objects.filter(organization=organization, is_active=True).update(last_seen=latest_reading.timestamp)

        self.stdout.write("Seeding: training event classifier")
        train_event_classifier()
        self.stdout.write("Seeding: running anomaly analysis")
        analysis = run_anomaly_analysis(organization)
        self.stdout.write("Seeding: running threat detection")
        detections = run_threat_detection(organization)
        incidents = 0
        for finding in AnomalyFinding.objects.filter(organization=organization, severity__in=["high", "critical"]):
            if create_incident_from_finding(finding):
                incidents += 1
        self.stdout.write("Seeding: generating overview report")
        generate_report(organization, "GridShield Simulation Overview", "overview", "json")

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(assets)} assets, {readings} readings, {scada_count} SCADA events, "
                f"{mqtt_count} MQTT messages, {network_count} network events, "
                    f"{sum(len(items) for items in analysis.values())} findings, {len(detections)} detections, and {incidents} active incidents."

            )
        )
