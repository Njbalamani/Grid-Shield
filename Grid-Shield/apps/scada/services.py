import csv
import io
import json
import re
from collections import defaultdict
from datetime import timedelta

from dateutil.parser import isoparse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.ai.models import AnomalyFinding
from apps.ai.services import create_anomaly_finding
from apps.assets.models import IndustrialAsset
from apps.core.utils import safe_float
from apps.scada.models import SCADAEvent, SCADAImport

LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?)\s+"
    r"(?P<asset>\S+)\s+(?P<event_type>\S+)\s+"
    r"(?P<severity>INFO|WARNING|CRITICAL)\s+"
    r"(?P<value>-?\d+(?:\.\d+)?)\s*(?P<message>.*)$",
    re.IGNORECASE,
)
EVENT_TYPES = {
    "start": "startup",
    "startup": "startup",
    "stop": "shutdown",
    "shutdown": "shutdown",
    "alarm": "alarm",
    "ack": "acknowledgement",
    "acknowledgement": "acknowledgement",
    "setpoint": "setpoint_change",
    "setpoint_change": "setpoint_change",
    "state": "state_change",
    "state_change": "state_change",
    "comm": "communication",
    "communication": "communication",
    "maintenance": "maintenance",
}


def parse_timestamp(value):
    if isinstance(value, timezone.datetime):
        parsed = value
    else:
        text = str(value or "").strip()
        parsed = parse_datetime(text)
        if parsed is None:
            try:
                parsed = isoparse(text)
            except (ValueError, TypeError):
                parsed = timezone.now()
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def normalize_record(record, organization):
    if not isinstance(record, dict):
        return None
    timestamp = parse_timestamp(record.get("timestamp") or record.get("time") or record.get("ts") or record.get("date"))
    asset_key = record.get("asset_id") or record.get("asset") or record.get("device") or record.get("device_id") or ""
    asset = IndustrialAsset.objects.filter(organization=organization, asset_id=asset_key).first()
    if not asset and asset_key:
        asset = IndustrialAsset.objects.filter(organization=organization, name__iexact=str(asset_key)).first()
    raw_event_type = str(record.get("event_type") or record.get("event") or record.get("type") or "unknown").strip().lower()
    event_type = EVENT_TYPES.get(raw_event_type, raw_event_type if raw_event_type in EVENT_TYPES.values() else "unknown")
    raw_severity = str(record.get("severity") or "info").strip().lower()
    severity = raw_severity if raw_severity in {"info", "warning", "critical"} else "info"
    return {
        "event_id": str(record.get("event_id") or record.get("id") or ""),
        "timestamp": timestamp,
        "asset": asset,
        "event_type": event_type,
        "severity": severity,
        "value": safe_float(record.get("value")),
        "message": str(record.get("message") or record.get("description") or ""),
        "raw_data": json.dumps(record, default=str),
        "source": str(record.get("source") or "import"),
    }


def parse_scada_text(text):
    content = str(text or "").strip()
    if not content:
        return []

    if content.startswith("[") or content.startswith("{"):
        try:
            payload = json.loads(content)
            records = payload if isinstance(payload, list) else [payload]
            return [item for item in (normalize_record(record, None) for record in records) if item]
        except json.JSONDecodeError:
            pass

    records = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("{"):
            try:
                records.append(json.loads(line))
                continue
            except json.JSONDecodeError:
                pass
        match = LOG_PATTERN.match(line)
        if match:
            data = match.groupdict()
            records.append({**data, "message": data.get("message", "")})
        else:
            records.append({"timestamp": timezone.now().isoformat(), "event_type": "unknown", "severity": "info", "message": line})

    header = content.splitlines()[0]
    if "," in header and any(key in header.lower() for key in ["timestamp", "time", "event", "asset"]):
        reader = csv.DictReader(io.StringIO(content))
        records = [row for row in reader]
    return records


def ingest_scada_text(organization, text, file_name="uploaded-log", imported_by=None, source="import"):
    import_record = SCADAImport.objects.create(
        organization=organization,
        file_name=file_name,
        source_type=source,
        imported_by=imported_by,
        status="pending",
    )
    raw_records = parse_scada_text(text)
    created = 0
    for raw in raw_records:
        record = normalize_record(raw, organization)
        if not record:
            continue
        SCADAEvent.objects.create(
            organization=organization,
            event_id=record["event_id"],
            timestamp=record["timestamp"],
            asset=record["asset"],
            event_type=record["event_type"],
            severity=record["severity"],
            value=record["value"],
            message=record["message"],
            raw_data=record["raw_data"],
            source=record["source"] if record["source"] in {"simulation", "import", "scada_log"} else source,
            data_source=source,
            metadata={"file_name": file_name},
        )
        created += 1

    findings = analyze_scada_events(organization)
    import_record.records_count = created
    import_record.anomalies_count = len(findings)
    import_record.status = "completed"
    import_record.summary = {"event_types": sorted({item.get("event_type", "unknown") for item in raw_records if isinstance(item, dict)})}
    import_record.save()
    return {"import_id": import_record.pk, "records": created, "findings": len(findings)}


def analyze_scada_events(organization):
    now = timezone.now()
    recent = list(SCADAEvent.objects.filter(organization=organization, timestamp__gte=now - timedelta(hours=24)))
    findings = []

    for event in recent:
        if event.severity != "critical":
            continue
        title = f"Critical SCADA event: {event.event_type}"
        if AnomalyFinding.objects.filter(organization=organization, kind="scada", title=title, detected_at=event.timestamp).exists():
            continue
        findings.append(
            create_anomaly_finding(
                organization=organization,
                kind="scada",
                severity="high",
                title=title,
                description=f"SCADA event reported critical severity: {event.message or event.event_type}.",
                asset=event.asset,
                detector="SCADA severity rule",
                score=85,
                evidence={"event_id": event.pk, "event_type": event.event_type, "value": event.value},
                recommendation="Review the associated asset state and recent operator actions.",
                detected_at=event.timestamp,
            )
        )

    bursts = defaultdict(list)
    for event in recent:
        if event.timestamp >= now - timedelta(minutes=30):
            bursts[(event.asset_id, event.event_type)].append(event)
    for (asset_id, event_type), events in bursts.items():
        if len(events) <= 6:
            continue
        title = f"Repeated {event_type} events on industrial asset"
        latest = max(event.timestamp for event in events)
        if AnomalyFinding.objects.filter(organization=organization, kind="scada", title=title, detected_at=latest).exists():
            continue
        findings.append(
            create_anomaly_finding(
                organization=organization,
                kind="scada",
                severity="medium",
                title=title,
                description=f"{len(events)} {event_type} events were recorded within 30 minutes.",
                asset_id=asset_id,
                detector="SCADA frequency rule",
                score=min(100, len(events) * 7),
                evidence={"count": len(events), "window_minutes": 30, "event_type": event_type},
                recommendation="Compare this burst against the maintenance schedule and normal operating baseline.",
                detected_at=latest,
            )
        )

    for event in recent:
        if event.event_type != "setpoint_change" or 6 <= event.timestamp.hour <= 20:
            continue
        title = f"Off-hours setpoint change on {event.asset.name if event.asset else 'unknown asset'}"
        if AnomalyFinding.objects.filter(organization=organization, kind="scada", title=title, detected_at=event.timestamp).exists():
            continue
        findings.append(
            create_anomaly_finding(
                organization=organization,
                kind="scada",
                severity="high",
                title=title,
                description=f"A setpoint change was recorded at {event.timestamp:%H:%M} UTC.",
                asset=event.asset,
                detector="SCADA time rule",
                score=75,
                evidence={"event_id": event.pk, "hour": event.timestamp.hour, "value": event.value},
                recommendation="Confirm authorization with the shift supervisor and review the change record.",
                detected_at=event.timestamp,
            )
        )
    return findings
