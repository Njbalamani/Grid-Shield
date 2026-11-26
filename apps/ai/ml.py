from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

from apps.ai.models import ModelPerformance

FEATURE_COLUMNS = ["hour", "minute", "severity_code", "value", "topic_length", "payload_size", "byte_volume"]

_MODEL_CACHE = None


def build_training_frame():
    from apps.mqtt.models import MQTTMessage
    from apps.network.models import NetworkEvent
    from apps.scada.models import SCADAEvent
    from apps.sensors.models import SensorReading

    rows = []
    severity_map = {"info": 0, "low": 0, "warning": 1, "high": 2, "critical": 3}

    for event in SCADAEvent.objects.all()[:600]:
        rows.append(
            {
                "hour": event.timestamp.hour,
                "minute": event.timestamp.minute,
                "severity_code": severity_map.get(event.severity, 0),
                "value": event.value or 0,
                "topic_length": 0,
                "payload_size": len(event.message or ""),
                "byte_volume": 0,
                "label": 1 if event.severity in {"warning", "critical"} else 0,
            }
        )

    for message in MQTTMessage.objects.all()[:600]:
        rows.append(
            {
                "hour": message.received_at.hour,
                "minute": message.received_at.minute,
                "severity_code": 0 if message.is_authorized else 3,
                "value": 0,
                "topic_length": len(message.topic),
                "payload_size": len(str(message.payload)),
                "byte_volume": 0,
                "label": 0 if message.is_authorized else 1,
            }
        )

    for event in NetworkEvent.objects.all()[:600]:
        rows.append(
            {
                "hour": event.timestamp.hour,
                "minute": event.timestamp.minute,
                "severity_code": 0,
                "value": 0,
                "topic_length": 0,
                "payload_size": 0,
                "byte_volume": event.bytes_sent + event.bytes_received,
                "label": 1 if event.bytes_sent + event.bytes_received > 500000 else 0,
            }
        )

    for reading in SensorReading.objects.all()[:600]:
        rows.append(
            {
                "hour": reading.timestamp.hour,
                "minute": reading.timestamp.minute,
                "severity_code": 0,
                "value": reading.value,
                "topic_length": 0,
                "payload_size": 0,
                "byte_volume": 0,
                "label": 0,
            }
        )

    frame = pd.DataFrame(rows, columns=FEATURE_COLUMNS + ["label"])
    if frame.empty or frame["label"].nunique() < 2:
        rng = np.random.default_rng(7)
        synthetic = []
        for index in range(80):
            suspicious = index >= 60
            synthetic.append(
                {
                    "hour": int(rng.integers(0, 24)),
                    "minute": int(rng.integers(0, 60)),
                    "severity_code": int(rng.integers(2, 4)) if suspicious else int(rng.integers(0, 2)),
                    "value": float(rng.normal(900 if suspicious else 50, 15)),
                    "topic_length": int(rng.integers(30, 90)) if suspicious else int(rng.integers(8, 30)),
                    "payload_size": int(rng.integers(500, 2000)) if suspicious else int(rng.integers(20, 200)),
                    "byte_volume": float(rng.integers(500000, 2000000)) if suspicious else float(rng.integers(100, 50000)),
                    "label": int(suspicious),
                }
            )
        frame = pd.DataFrame(synthetic, columns=FEATURE_COLUMNS + ["label"])
    return frame


def model_path():
    return Path(settings.GRIDSHIELD_MODEL_DIR) / "event_classifier.joblib"


def train_event_classifier():
    frame = build_training_frame()
    features = frame[FEATURE_COLUMNS]
    labels = frame["label"].astype(int)
    if len(frame) >= 30 and labels.nunique() == 2 and labels.value_counts().min() >= 2:
        train_x, test_x, train_y, test_y = train_test_split(
            features,
            labels,
            test_size=0.25,
            random_state=42,
            stratify=labels,
        )
    else:
        train_x, test_x, train_y, test_y = features, features, labels, labels
    model = RandomForestClassifier(
        n_estimators=80,
        max_depth=10,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(train_x, train_y)
    predictions = model.predict(test_x)
    metrics = {
        "accuracy": float(accuracy_score(test_y, predictions)),
        "precision": float(precision_score(test_y, predictions, zero_division=0)),
        "recall": float(recall_score(test_y, predictions, zero_division=0)),
        "f1_score": float(f1_score(test_y, predictions, zero_division=0)),
    }
    joblib.dump({"model": model, "features": FEATURE_COLUMNS}, model_path())
    global _MODEL_CACHE
    _MODEL_CACHE = model
    ModelPerformance.objects.create(
        model_name="GridShield Event Classifier",
        model_type="RandomForestClassifier",
        dataset_size=len(frame),
        parameters={"n_estimators": 80, "max_depth": 10, "class_weight": "balanced", "features": FEATURE_COLUMNS},
        **metrics,
    )
    return model


def load_or_train_model():
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    path = model_path()
    if path.exists():
        payload = joblib.load(path)
        _MODEL_CACHE = payload["model"]
        return _MODEL_CACHE
    return train_event_classifier()


def model_feature_importance():
    model = load_or_train_model()
    importances = getattr(model, "feature_importances_", None)
    if importances is None:
        return []
    ranked = sorted(
        [(column, float(weight)) for column, weight in zip(FEATURE_COLUMNS, importances)],
        key=lambda item: item[1],
        reverse=True,
    )
    total = sum(weight for _, weight in ranked) or 1.0
    return [{"feature": column, "importance": round(weight / total, 4)} for column, weight in ranked]


def predict_event_risk(feature_values):
    model = load_or_train_model()
    frame = pd.DataFrame([{column: feature_values.get(column, 0) for column in FEATURE_COLUMNS}])
    probabilities = model.predict_proba(frame)[0]
    suspicious_index = list(model.classes_).index(1) if 1 in model.classes_ else -1
    probability = float(probabilities[suspicious_index]) if suspicious_index >= 0 else 0.0
    return {
        "risk_score": int(round(probability * 100)),
        "confidence": probability,
        "model_name": "RandomForestClassifier",
        "features": {column: float(frame.iloc[0][column]) for column in FEATURE_COLUMNS},
    }
