from rest_framework import serializers

from apps.ai.models import AnomalyFinding, ModelPerformance, ThreatDetection


class AnomalyFindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnomalyFinding
        fields = [
            "id",
            "organization",
            "asset",
            "kind",
            "severity",
            "title",
            "description",
            "detector",
            "score",
            "evidence",
            "recommendation",
            "status",
            "detected_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class ThreatDetectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThreatDetection
        fields = [
            "id",
            "organization",
            "finding",
            "asset",
            "title",
            "category",
            "risk_score",
            "confidence",
            "model_name",
            "features",
            "explanation",
            "status",
            "detected_at",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class ModelPerformanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelPerformance
        fields = [
            "id",
            "model_name",
            "model_type",
            "dataset_size",
            "accuracy",
            "precision",
            "recall",
            "f1_score",
            "trained_at",
            "parameters",
        ]
        read_only_fields = ["trained_at"]
