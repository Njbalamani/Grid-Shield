import tempfile

from django.test import TestCase, override_settings

from apps.ai.ml import train_event_classifier
from apps.ai.models import ModelPerformance, ThreatDetection
from apps.ai.services import create_anomaly_finding, run_threat_detection
from apps.assets.services import create_asset
from apps.core.models import Organization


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
