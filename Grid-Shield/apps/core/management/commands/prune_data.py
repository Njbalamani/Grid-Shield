import json
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.ai.models import AnomalyFinding, ThreatDetection
from apps.core.models import AuditLog
from apps.incidents.models import SecurityIncident
from apps.mqtt.models import MQTTMessage
from apps.network.models import NetworkEvent
from apps.scada.models import SCADAEvent
from apps.sensors.models import SensorReading


class Command(BaseCommand):
    help = "Prune aged telemetry and, with explicit flags, closed investigation records."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=90, help="Delete records older than this many days.")
        parser.add_argument("--dry-run", action="store_true", help="Report matching rows without deleting them.")
        parser.add_argument("--confirm", action="store_true", help="Confirm actual deletion.")
        parser.add_argument("--include-findings", action="store_true", help="Also prune resolved findings and detections.")
        parser.add_argument("--include-incidents", action="store_true", help="Also prune resolved and closed incidents.")
        parser.add_argument("--include-audit-logs", action="store_true", help="Also prune aged audit logs.")

    def handle(self, *args, **options):
        days = options["days"]
        if days < 1:
            raise CommandError("--days must be at least 1.")
        if not options["dry_run"] and not options["confirm"]:
            raise CommandError("Refusing to delete without --confirm; use --dry-run to preview.")

        cutoff = timezone.now() - timedelta(days=days)
        targets = [
            ("SensorReading", SensorReading.objects.filter(timestamp__lt=cutoff)),
            ("SCADAEvent", SCADAEvent.objects.filter(timestamp__lt=cutoff)),
            ("MQTTMessage", MQTTMessage.objects.filter(received_at__lt=cutoff)),
            ("NetworkEvent", NetworkEvent.objects.filter(timestamp__lt=cutoff)),
        ]
        if options["include_incidents"]:
            targets.append(
                (
                    "SecurityIncident",
                    SecurityIncident.objects.filter(created_at__lt=cutoff, status__in=["resolved", "closed"]),
                )
            )
        if options["include_findings"]:
            targets.append(
                (
                    "AnomalyFinding",
                    AnomalyFinding.objects.filter(detected_at__lt=cutoff, status__in=["resolved", "false_positive"]),
                )
            )
            targets.append(
                (
                    "ThreatDetection",
                    ThreatDetection.objects.filter(detected_at__lt=cutoff, status="resolved"),
                )
            )
        if options["include_audit_logs"]:
            targets.append(("AuditLog", AuditLog.objects.filter(created_at__lt=cutoff)))

        counts = {}
        for label, queryset in targets:
            counts[label] = queryset.count()
            if not options["dry_run"]:
                queryset.delete()

        payload = {
            "cutoff": cutoff.isoformat(),
            "dry_run": options["dry_run"],
            "counts": counts,
            "total": sum(counts.values()),
        }
        self.stdout.write(self.style.SUCCESS(json.dumps(payload, indent=2)))
