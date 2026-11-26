from collections import defaultdict
from datetime import timedelta

import numpy as np
from django.utils import timezone

from apps.ai.models import AnomalyFinding
from apps.ai.services import create_anomaly_finding
from apps.assets.models import AssetRelationship, IndustrialAsset
from apps.network.models import NetworkEvent


def resolve_asset(organization, identifier):
    if not identifier:
        return None
    return IndustrialAsset.objects.filter(organization=organization, asset_id=identifier).first() or IndustrialAsset.objects.filter(
        organization=organization, name__iexact=str(identifier)
    ).first()


def create_network_event(
    organization,
    protocol,
    timestamp=None,
    source_asset=None,
    destination_asset=None,
    source_port=None,
    destination_port=None,
    bytes_sent=0,
    bytes_received=0,
    duration_ms=0,
    data_source="simulation",
    raw_data="",
    metadata=None,
):
    return NetworkEvent.objects.create(
        organization=organization,
        source_asset=source_asset,
        destination_asset=destination_asset,
        protocol=protocol,
        source_port=source_port,
        destination_port=destination_port,
        bytes_sent=int(bytes_sent or 0),
        bytes_received=int(bytes_received or 0),
        duration_ms=float(duration_ms or 0),
        timestamp=timestamp or timezone.now(),
        data_source=data_source,
        raw_data=raw_data,
        metadata=metadata or {},
    )


def ingest_network_event(organization, record, data_source="import"):
    if not isinstance(record, dict):
        raise ValueError("Network record must be an object.")
    source_asset = resolve_asset(organization, record.get("source_asset") or record.get("source"))
    destination_asset = resolve_asset(organization, record.get("destination_asset") or record.get("destination"))
    timestamp = timezone.now()
    raw_timestamp = record.get("timestamp")
    if raw_timestamp:
        from apps.scada.services import parse_timestamp

        timestamp = parse_timestamp(raw_timestamp)
    return create_network_event(
        organization=organization,
        protocol=str(record.get("protocol") or "unknown"),
        timestamp=timestamp,
        source_asset=source_asset,
        destination_asset=destination_asset,
        source_port=record.get("source_port"),
        destination_port=record.get("destination_port"),
        bytes_sent=record.get("bytes_sent", 0),
        bytes_received=record.get("bytes_received", 0),
        duration_ms=record.get("duration_ms", 0),
        data_source=data_source,
        raw_data=str(record),
        metadata={key: value for key, value in record.items() if key not in {"timestamp", "source", "destination"}},
    )


def analyze_network_events(organization):
    events = list(NetworkEvent.objects.filter(organization=organization, timestamp__gte=timezone.now() - timedelta(hours=24)))
    if not events:
        return []

    pair_stats = defaultdict(lambda: {"count": 0, "bytes": 0, "latest": None, "protocols": set()})
    for event in events:
        key = (event.source_asset_id, event.destination_asset_id)
        stats = pair_stats[key]
        stats["count"] += 1
        stats["bytes"] += event.bytes_sent + event.bytes_received
        stats["latest"] = event.timestamp if stats["latest"] is None or event.timestamp > stats["latest"] else stats["latest"]
        stats["protocols"].add(event.protocol)

    average_count = sum(item["count"] for item in pair_stats.values()) / max(len(pair_stats), 1)
    findings = []

    for (source_id, destination_id), stats in pair_stats.items():
        source = IndustrialAsset.objects.filter(pk=source_id).first() if source_id else None
        destination = IndustrialAsset.objects.filter(pk=destination_id).first() if destination_id else None
        related = False
        if source_id and destination_id:
            related = AssetRelationship.objects.filter(source_id=source_id, target_id=destination_id).exists() or AssetRelationship.objects.filter(
                source_id=destination_id, target_id=source_id
            ).exists()

        if stats["count"] > max(8, average_count * 3):
            title = f"High-frequency industrial network communication ({stats['count']} events)"
            if not AnomalyFinding.objects.filter(organization=organization, kind="network", title=title, detected_at=stats["latest"]).exists():
                findings.append(
                    create_anomaly_finding(
                        organization=organization,
                        kind="network",
                        severity="high",
                        title=title,
                        description=f"Device pair exchanged {stats['count']} events in 24 hours against an average of {average_count:.1f}.",
                        asset=source,
                        detector="Network frequency baseline",
                        score=min(100, round(stats["count"] * 5, 2)),
                        evidence={
                            "source_asset": source.asset_id if source else "unknown",
                            "destination_asset": destination.asset_id if destination else "unknown",
                            "count": stats["count"],
                            "average": average_count,
                            "bytes": stats["bytes"],
                            "protocols": sorted(stats["protocols"]),
                        },
                        recommendation="Confirm the communication is part of an approved industrial workflow.",
                        detected_at=stats["latest"],
                    )
                )

        if source and destination and not related and (source.zone != destination.zone or source.device_group_id != destination.device_group_id):
            title = f"Unexpected cross-zone communication: {source.name} to {destination.name}"
            if not AnomalyFinding.objects.filter(organization=organization, kind="network", title=title, detected_at=stats["latest"]).exists():
                findings.append(
                    create_anomaly_finding(
                        organization=organization,
                        kind="network",
                        severity="high" if source.zone != destination.zone else "medium",
                        title=title,
                        description="Communication crossed an asset zone or device-group boundary without a recorded relationship.",
                        asset=source,
                        detector="Network relationship rule",
                        score=70,
                        evidence={
                            "source_asset": source.asset_id,
                            "destination_asset": destination.asset_id,
                            "source_zone": source.zone,
                            "destination_zone": destination.zone,
                            "byte_volume": stats["bytes"],
                        },
                        recommendation="Review network segmentation policy and verify the destination asset identity.",
                        detected_at=stats["latest"],
                    )
                )
    return findings


def simulate_network_traffic(organization, count=50, include_anomaly=False):
    assets = list(IndustrialAsset.objects.filter(organization=organization, is_active=True))
    if not assets:
        return 0
    rng = np.random.default_rng(918)
    protocols = ["modbus", "tcp", "mqtt", "opcua"]
    for index in range(count):
        source = assets[index % len(assets)]
        destination = assets[(index + 1) % len(assets)]
        bytes_sent = int(rng.integers(200, 8000))
        if include_anomaly and index >= count - 12:
            bytes_sent = int(rng.integers(900000, 1800000))
        create_network_event(
            organization=organization,
            protocol=protocols[index % len(protocols)],
            timestamp=timezone.now() - timedelta(seconds=(count - index) * 30),
            source_asset=source,
            destination_asset=destination,
            source_port=502 if protocols[index % len(protocols)] == "modbus" else int(rng.integers(1024, 65535)),
            destination_port=502 if protocols[index % len(protocols)] == "modbus" else 443,
            bytes_sent=bytes_sent,
            bytes_received=int(rng.integers(100, 4000)),
            duration_ms=float(rng.uniform(5, 300)),
            data_source="simulation",
        )
    return count
