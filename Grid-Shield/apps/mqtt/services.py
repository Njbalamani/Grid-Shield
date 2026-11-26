import json
import math

import numpy as np
from django.conf import settings
from django.utils import timezone

from apps.ai.services import create_anomaly_finding
from apps.assets.models import IndustrialAsset
from apps.core.utils import topic_matches
from apps.mqtt.models import MQTTMessage, MQTTSubscription, MQTTTopicActivity

ALLOWED_KEYS = {"metric", "value", "unit", "status", "state", "asset_id", "timestamp", "sequence"}


def configured_topics(organization=None):
    topics = list(settings.GRIDSHIELD_MQTT_TOPICS)
    if organization:
        topics.extend(
            MQTTSubscription.objects.filter(organization=organization, enabled=True).values_list("topic", flat=True)
        )
    return list(dict.fromkeys(topics))


def is_topic_authorized(topic, organization=None):
    return any(topic_matches(topic, pattern) for pattern in configured_topics(organization))


def validate_payload(payload):
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError("MQTT payload must be valid JSON.") from exc
    if not isinstance(payload, dict):
        raise ValueError("MQTT payload must be a JSON object.")
    if not set(payload).intersection(ALLOWED_KEYS):
        raise ValueError("MQTT payload does not contain recognized monitoring fields.")
    if "value" in payload:
        try:
            value = float(payload["value"])
        except (TypeError, ValueError) as exc:
            raise ValueError("MQTT value must be numeric.") from exc
        if not math.isfinite(value):
            raise ValueError("MQTT value must be finite.")
    return payload


def update_topic_activity(organization, topic, received_at):
    activity, _ = MQTTTopicActivity.objects.get_or_create(organization=organization, topic=topic)
    recent_count = MQTTMessage.objects.filter(
        organization=organization,
        topic=topic,
        received_at__gte=received_at - timezone.timedelta(minutes=5),
    ).count()
    baseline_count = MQTTMessage.objects.filter(
        organization=organization,
        topic=topic,
        received_at__gte=received_at - timezone.timedelta(minutes=60),
        received_at__lt=received_at - timezone.timedelta(minutes=5),
    ).count()
    current_rate = recent_count / 5.0
    baseline_rate = baseline_count / 55.0 if baseline_count else 0.0
    anomaly_score = 0.0 if baseline_rate == 0 else current_rate / (baseline_rate + 0.1)
    if baseline_rate == 0 and recent_count > 3:
        anomaly_score = float(recent_count)

    activity.message_count += 1
    activity.current_rate = round(current_rate, 3)
    activity.baseline_rate = round(baseline_rate, 3)
    activity.anomaly_score = round(anomaly_score, 3)
    activity.last_seen = received_at
    activity.save()
    return activity, current_rate, baseline_rate, anomaly_score


def ingest_mqtt_message(organization, topic, payload, asset=None, broker="", qos=0, retained=False, received_at=None, data_source="simulation"):
    received_at = received_at or timezone.now()
    authorized = is_topic_authorized(topic, organization)
    validation_error = None
    try:
        normalized = validate_payload(payload)
        payload_text = ""
    except ValueError as exc:
        validation_error = str(exc)
        normalized = {}
        payload_text = str(payload)

    if not asset:
        asset_key = normalized.get("asset_id")
        if asset_key:
            asset = IndustrialAsset.objects.filter(organization=organization, asset_id=asset_key).first()
        if not asset:
            parts = topic.split("/")
            if len(parts) > 1:
                asset = IndustrialAsset.objects.filter(organization=organization, asset_id__iexact=parts[1]).first()

    message = MQTTMessage.objects.create(
        organization=organization,
        asset=asset,
        topic=topic,
        payload=normalized,
        payload_text=payload_text,
        qos=qos,
        retained=retained,
        broker=broker,
        received_at=received_at,
        data_source=data_source,
        is_authorized=authorized,
        metadata={"validation_error": validation_error} if validation_error else {},
    )
    activity, current_rate, baseline_rate, anomaly_score = update_topic_activity(organization, topic, received_at)

    if not authorized:
        create_anomaly_finding(
            organization=organization,
            kind="mqtt",
            severity="high",
            title=f"Unauthorized MQTT topic activity: {topic}",
            description="A message was observed on a topic outside the authorized monitoring allow-list.",
            asset=asset,
            detector="MQTT topic allow-list",
            score=90,
            evidence={"topic": topic, "message_id": message.pk},
            recommendation="Verify broker ACLs and remove unauthorized publishers.",
            detected_at=received_at,
        )
    if validation_error:
        create_anomaly_finding(
            organization=organization,
            kind="mqtt",
            severity="medium",
            title=f"Invalid MQTT payload on {topic}",
            description=validation_error,
            asset=asset,
            detector="MQTT schema validation",
            score=60,
            evidence={"topic": topic, "message_id": message.pk},
            recommendation="Validate publisher output before allowing the topic in production monitoring.",
            detected_at=received_at,
        )
    if current_rate > max(3.0, baseline_rate * 3) and recent_count_guard(organization, topic, received_at):
        create_anomaly_finding(
            organization=organization,
            kind="mqtt",
            severity="high",
            title=f"Abnormal MQTT message frequency on {topic}",
            description=f"Current rate {current_rate:.2f}/min exceeds baseline {baseline_rate:.2f}/min.",
            asset=asset,
            detector="MQTT frequency baseline",
            score=min(100, round(anomaly_score * 20, 2)),
            evidence={
                "topic": topic,
                "current_rate": current_rate,
                "baseline_rate": baseline_rate,
                "anomaly_score": anomaly_score,
            },
            recommendation="Inspect publisher behavior and confirm the traffic is expected.",
            detected_at=received_at,
        )
    return message


def recent_count_guard(organization, topic, received_at):
    count = MQTTMessage.objects.filter(
        organization=organization,
        topic=topic,
        received_at__gte=received_at - timezone.timedelta(minutes=5),
    ).count()
    return count > 5


def analyze_mqtt_activity(organization):
    findings = []
    for activity in MQTTTopicActivity.objects.filter(organization=organization, anomaly_score__gte=4):
        title = f"Elevated MQTT activity on {activity.topic}"
        if activity.last_seen and MQTTMessage.objects.filter(
            organization=organization,
            topic=activity.topic,
            received_at=activity.last_seen,
        ).exists():
            existing = create_anomaly_finding(
                organization=organization,
                kind="mqtt",
                severity="medium",
                title=title,
                description=f"Message rate score {activity.anomaly_score:.2f} exceeds the configured baseline.",
                detector="MQTT activity review",
                score=activity.anomaly_score,
                evidence={"topic": activity.topic, "current_rate": activity.current_rate, "baseline_rate": activity.baseline_rate},
                recommendation="Review recent publishers for this topic.",
                detected_at=activity.last_seen,
            )
            findings.append(existing)
    return findings


def simulate_mqtt_traffic(organization, count=20, include_anomaly=False):
    rng = np.random.default_rng(411)
    topics = configured_topics(organization)
    if not topics:
        return 0
    assets = list(IndustrialAsset.objects.filter(organization=organization, is_active=True))
    for index in range(count):
        topic = topics[index % len(topics)]
        if include_anomaly and index == count - 1:
            topic = "gridshield/unauthorized/control"
        payload = {
            "asset_id": assets[index % len(assets)].asset_id if assets else "UNKNOWN",
            "metric": "temperature",
            "value": float(rng.normal(62, 4)),
            "unit": "C",
            "sequence": index,
        }
        if include_anomaly and index == count - 2:
            payload["value"] = 800.0
        ingest_mqtt_message(
            organization=organization,
            topic=topic,
            payload=payload,
            broker="simulated-broker",
            received_at=timezone.now() - timezone.timedelta(seconds=(count - index) * 2),
            data_source="simulation",
        )
    return count
