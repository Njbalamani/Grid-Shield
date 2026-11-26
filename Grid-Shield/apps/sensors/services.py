import math
from datetime import timedelta

import numpy as np
from django.utils import timezone

from apps.assets.models import IndustrialAsset
from apps.sensors.anomaly import analyze_sensor_metrics
from apps.sensors.models import SensorReading

BASELINES = {
    "temperature": {"value": 62.0, "std": 4.5, "unit": "C"},
    "pressure": {"value": 4.2, "std": 0.35, "unit": "bar"},
    "voltage": {"value": 230.0, "std": 6.0, "unit": "V"},
    "current": {"value": 18.0, "std": 2.2, "unit": "A"},
    "vibration": {"value": 1.4, "std": 0.3, "unit": "mm/s"},
    "flow": {"value": 78.0, "std": 7.0, "unit": "L/min"},
    "humidity": {"value": 45.0, "std": 5.0, "unit": "%"},
}


def create_sensor_reading(organization, asset, metric, value, timestamp=None, unit=None, data_source="simulation", metadata=None):
    numeric_value = float(value)
    if not math.isfinite(numeric_value):
        raise ValueError("Sensor value must be finite.")
    unit = unit or BASELINES.get(metric, {}).get("unit", "")
    reading, _ = SensorReading.objects.update_or_create(
        organization=organization,
        asset=asset,
        metric=metric,
        timestamp=timestamp or timezone.now(),
        data_source=data_source,
        defaults={
            "value": numeric_value,
            "unit": unit,
            "is_simulated": data_source == "simulation",
            "metadata": metadata or {},
        },
    )
    return reading


def generate_simulated_readings(organization, asset=None, hours=24, interval_minutes=15, include_anomaly=True):
    assets = [asset] if asset else list(IndustrialAsset.objects.filter(organization=organization, is_active=True, is_simulated=True))
    if not assets:
        return 0

    rng = np.random.default_rng(20261125)
    now = timezone.now().replace(minute=0, second=0, microsecond=0)
    steps = max(1, int(hours * 60 / interval_minutes))
    count = 0
    anomaly_asset = assets[0]
    anomaly_metric = "temperature"
    anomaly_step = max(1, steps - 3)

    for step in range(steps, 0, -1):
        timestamp = now - timedelta(minutes=step * interval_minutes)
        for current_asset in assets:
            for metric, baseline in BASELINES.items():
                value = float(rng.normal(baseline["value"], baseline["std"]))
                if include_anomaly and current_asset.pk == anomaly_asset.pk and metric == anomaly_metric and step == anomaly_step:
                    value = baseline["value"] + baseline["std"] * 12
                create_sensor_reading(
                    organization=organization,
                    asset=current_asset,
                    metric=metric,
                    value=round(value, 4),
                    timestamp=timestamp,
                    unit=baseline["unit"],
                    data_source="simulation",
                    metadata={"generator": "GridShield synthetic environment"},
                )
                count += 1
    return count


def analyze_sensor_anomalies(organization, asset=None):
    assets = [asset] if asset else list(IndustrialAsset.objects.filter(organization=organization, is_active=True))
    return analyze_sensor_metrics(organization, assets=assets)


def simulation_summary(organization):
    queryset = SensorReading.objects.filter(organization=organization)
    return {
        "total": queryset.count(),
        "simulated": queryset.filter(is_simulated=True).count(),
        "metrics": list(queryset.values_list("metric", flat=True).distinct()),
    }
