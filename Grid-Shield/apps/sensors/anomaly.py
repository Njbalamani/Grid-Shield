from collections import defaultdict

import pandas as pd
from django.conf import settings
from sklearn.ensemble import IsolationForest

from apps.ai.models import AnomalyFinding
from apps.ai.services import create_anomaly_finding
from apps.assets.models import IndustrialAsset
from apps.sensors.models import SensorReading

SENSOR_FEATURES = ["value", "rolling_mean", "rolling_std", "delta", "hour"]


def analyze_sensor_series(organization, asset, metric, readings=None):
    queryset = readings if readings is not None else SensorReading.objects.filter(organization=organization, asset=asset, metric=metric)
    rows = list(queryset.order_by("timestamp").values("id", "timestamp", "value", "unit"))
    if len(rows) < 5:
        return []

    frame = pd.DataFrame(rows)
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame.dropna(subset=["value"]).reset_index(drop=True)
    if len(frame) < 5:
        return []

    window = max(3, min(settings.GRIDSHIELD_SENSOR_WINDOW, len(frame) - 1))
    frame["rolling_mean"] = frame["value"].rolling(window=window, min_periods=1).mean()
    frame["rolling_std"] = frame["value"].rolling(window=window, min_periods=1).std().fillna(0.0)
    frame["delta"] = frame["value"].diff().abs().fillna(0.0)
    frame["hour"] = pd.to_datetime(frame["timestamp"], utc=True).dt.hour

    features = frame[SENSOR_FEATURES]
    model = IsolationForest(n_estimators=40, contamination=0.08, random_state=42)
    predictions = model.fit_predict(features)
    scores = model.decision_function(features)
    delta_threshold = max(float(frame["delta"].quantile(0.9)), 0.001)
    findings = []

    for index, row in frame.iterrows():
        if predictions[index] != -1:
            continue
        z_score = abs(float(row["value"]) - float(row["rolling_mean"])) / (float(row["rolling_std"]) + 1e-6)
        score = abs(float(scores[index]))
        reasons = []
        if z_score > 2.5:
            reasons.append(f"rolling z-score {z_score:.2f}")
        if float(row["delta"]) > delta_threshold:
            reasons.append(f"change {float(row['delta']):.2f} exceeded baseline {delta_threshold:.2f}")
        if int(row["hour"]) < 6 or int(row["hour"]) > 20:
            reasons.append(f"reading occurred at hour {int(row['hour'])}")
        if not reasons:
            reasons.append("isolated multivariate pattern")

        severity = "medium"
        if z_score > 6 or score > 0.45:
            severity = "critical"
        elif z_score > 3.5 or score > 0.3:
            severity = "high"

        title = f"{metric.replace('_', ' ').title()} anomaly on {asset.name}"
        detected_at = row["timestamp"]
        exists = AnomalyFinding.objects.filter(
            organization=organization,
            asset=asset,
            kind="sensor",
            detector="IsolationForest",
            title=title,
            detected_at=detected_at,
        ).exists()
        if exists:
            continue

        findings.append(
            create_anomaly_finding(
                organization=organization,
                kind="sensor",
                severity=severity,
                title=title,
                description=f"Isolation Forest flagged an unusual {metric} reading. Contributing factors: {', '.join(reasons)}.",
                asset=asset,
                detector="IsolationForest",
                score=round(float(max(z_score, score * 4)), 3),
                evidence={
                    "metric": metric,
                    "value": float(row["value"]),
                    "rolling_mean": float(row["rolling_mean"]),
                    "rolling_std": float(row["rolling_std"]),
                    "delta": float(row["delta"]),
                    "z_score": float(z_score),
                    "model_score": float(scores[index]),
                    "unit": row["unit"],
                    "reasons": reasons,
                },
                recommendation="Correlate the reading with SCADA events and nearby device communications before any operational decision.",
                detected_at=detected_at,
            )
        )
    return findings


def analyze_sensor_metrics(organization, assets=None):
    queryset = SensorReading.objects.filter(organization=organization).select_related("asset")
    if assets is not None:
        queryset = queryset.filter(asset__in=assets)
    rows = list(
        queryset.order_by("asset_id", "metric", "timestamp").values(
            "id", "asset_id", "metric", "timestamp", "value", "unit"
        )
    )
    asset_lookup = {asset.pk: asset for asset in IndustrialAsset.objects.filter(organization=organization)}
    grouped = defaultdict(lambda: defaultdict(list))
    for row in rows:
        grouped[row["metric"]][row["asset_id"]].append(row)

    findings = []
    window = max(3, min(settings.GRIDSHIELD_SENSOR_WINDOW, 240))
    for metric, by_asset in grouped.items():
        frames = []
        for asset_id, asset_rows in by_asset.items():
            frame = pd.DataFrame(asset_rows)
            frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
            frame = frame.dropna(subset=["value"]).reset_index(drop=True)
            if len(frame) < 5:
                continue
            local_window = min(window, len(frame) - 1)
            frame["rolling_mean"] = frame["value"].rolling(window=local_window, min_periods=1).mean()
            frame["rolling_std"] = frame["value"].rolling(window=local_window, min_periods=1).std().fillna(0.0)
            frame["delta"] = frame["value"].diff().abs().fillna(0.0)
            frame["hour"] = pd.to_datetime(frame["timestamp"], utc=True).dt.hour
            frames.append(frame)
        if not frames:
            continue

        combined = pd.concat(frames, ignore_index=True)
        model = IsolationForest(n_estimators=40, contamination=0.08, random_state=42)
        predictions = model.fit_predict(combined[SENSOR_FEATURES])
        scores = model.decision_function(combined[SENSOR_FEATURES])
        delta_threshold = max(float(combined["delta"].quantile(0.9)), 0.001)
        offset = 0
        for frame in frames:
            asset = asset_lookup.get(int(frame["asset_id"].iloc[0]))
            if asset is None:
                offset += len(frame)
                continue
            for local_index, row in frame.iterrows():
                index = offset + int(local_index)
                if predictions[index] != -1:
                    continue
                z_score = abs(float(row["value"]) - float(row["rolling_mean"])) / (float(row["rolling_std"]) + 1e-6)
                score = abs(float(scores[index]))
                reasons = []
                if z_score > 2.5:
                    reasons.append(f"rolling z-score {z_score:.2f}")
                if float(row["delta"]) > delta_threshold:
                    reasons.append(f"change {float(row['delta']):.2f} exceeded baseline {delta_threshold:.2f}")
                if int(row["hour"]) < 6 or int(row["hour"]) > 20:
                    reasons.append(f"reading occurred at hour {int(row['hour'])}")
                if not reasons:
                    reasons.append("isolated multivariate pattern")

                severity = "medium"
                if z_score > 6 or score > 0.45:
                    severity = "critical"
                elif z_score > 3.5 or score > 0.3:
                    severity = "high"

                title = f"{metric.replace('_', ' ').title()} anomaly on {asset.name}"
                detected_at = row["timestamp"]
                exists = AnomalyFinding.objects.filter(
                    organization=organization,
                    asset=asset,
                    kind="sensor",
                    detector="IsolationForest",
                    title=title,
                    detected_at=detected_at,
                ).exists()
                if exists:
                    continue

                findings.append(
                    create_anomaly_finding(
                        organization=organization,
                        kind="sensor",
                        severity=severity,
                        title=title,
                        description=f"Isolation Forest flagged an unusual {metric} reading. Contributing factors: {', '.join(reasons)}.",
                        asset=asset,
                        detector="IsolationForest",
                        score=round(float(max(z_score, score * 4)), 3),
                        evidence={
                            "metric": metric,
                            "value": float(row["value"]),
                            "rolling_mean": float(row["rolling_mean"]),
                            "rolling_std": float(row["rolling_std"]),
                            "delta": float(row["delta"]),
                            "z_score": float(z_score),
                            "model_score": float(scores[index]),
                            "unit": row["unit"],
                            "reasons": reasons,
                        },
                        recommendation="Correlate the reading with SCADA events and nearby device communications before any operational decision.",
                        detected_at=detected_at,
                    )
                )
            offset += len(frame)
    return findings
