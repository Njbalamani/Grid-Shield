import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.ai import ml
from apps.ai.ml import train_event_classifier
from apps.ai.models import ModelPerformance, ThreatDetection
from apps.ai.services import create_anomaly_finding, run_threat_detection
from apps.assets.services import create_asset
from apps.core.models import Organization

User = get_user_model()


class AITests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="AI Org", slug="ai-org")
        self.asset = create_asset(self.organization, "Pressure Sensor", "sensor", asset_id="GS-SEN-AI")
        self.finding = create_anomaly_finding(
            organization=self.organization,
            kind="sensor",
            severity="high",
            title="Unusual pressure pattern",
            description="Pressure moved outside its rolling baseline.",
            asset=self.asset,
            detector="IsolationForest",
            score=88,
            evidence={"metric": "pressure", "value": 12.4},
        )

    def test_classifier_training_records_model_performance(self):
        with tempfile.TemporaryDirectory() as directory, override_settings(GRIDSHIELD_MODEL_DIR=directory):
            model = train_event_classifier()
            self.assertIsNotNone(model)
            self.assertEqual(ModelPerformance.objects.count(), 1)
            performance = ModelPerformance.objects.first()
            self.assertEqual(performance.model_type, "RandomForestClassifier")
            self.assertGreaterEqual(performance.dataset_size, 2)

    def test_threat_detection_creates_explainable_detection(self):
        with tempfile.TemporaryDirectory() as directory, override_settings(GRIDSHIELD_MODEL_DIR=directory):
            detections = run_threat_detection(self.organization)
            self.assertEqual(len(detections), 1)
            detection = ThreatDetection.objects.first()
            self.assertEqual(detection.finding, self.finding)
            self.assertIn("Model confidence", detection.explanation)
            self.assertGreaterEqual(detection.risk_score, 0)

    def test_correlation_endpoint_groups_signals_for_same_asset(self):
        analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        create_anomaly_finding(
            organization=self.organization,
            kind="scada",
            severity="high",
            title="Pressure alarm sequence",
            asset=self.asset,
            detector="rule_engine",
            score=72,
        )
        client = APIClient()
        client.force_authenticate(analyst)

        response = client.get("/api/ai/correlate/?window=60&minimum_signals=2")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.data["group_count"], 1)
        group = response.data["groups"][0]
        self.assertEqual(group["asset_name"], "Pressure Sensor")
        self.assertGreaterEqual(group["signal_count"], 2)
        self.assertIn("sensor", group["kinds"])

    @override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"token": "20/min", "analysis": "2/min"}})
    def test_analysis_endpoint_throttles_repeated_runs(self):
        analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        client = APIClient(REMOTE_ADDR="10.20.30.41")
        client.force_authenticate(analyst)
        statuses = [client.post("/api/ai/analyze/", {}, format="json").status_code for _ in range(3)]
        self.assertEqual(statuses, [200, 200, 429])

    def test_explainability_endpoint_returns_ranked_feature_importances(self):
        analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)
        client = APIClient()
        client.force_authenticate(analyst)
        with tempfile.TemporaryDirectory() as directory, override_settings(GRIDSHIELD_MODEL_DIR=directory):
            ml._MODEL_CACHE = None
            try:
                response = client.get("/api/ai/explain/")
                self.assertEqual(response.status_code, 200)
                importances = response.data["feature_importances"]
                self.assertEqual(len(importances), 7)
                self.assertEqual(response.data["top_feature"], importances[0]["feature"])
                self.assertAlmostEqual(sum(item["importance"] for item in importances), 1.0, places=2)
            finally:
                ml._MODEL_CACHE = None
