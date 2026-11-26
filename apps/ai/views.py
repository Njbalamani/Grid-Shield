from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai.correlation import build_correlation_groups
from apps.ai.ml import FEATURE_COLUMNS, model_feature_importance
from apps.ai.models import AnomalyFinding, ModelPerformance, ThreatDetection
from apps.ai.serializers import AnomalyFindingSerializer, ModelPerformanceSerializer, ThreatDetectionSerializer
from apps.ai.services import run_anomaly_analysis, run_threat_detection
from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.throttling import AnalysisThrottle
from apps.core.utils import request_organization


def bounded_int(value, default, minimum, maximum):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class AnomalyFindingViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = AnomalyFinding.objects.all().select_related("asset", "organization")
    serializer_class = AnomalyFindingSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["title", "description", "detector"]
    ordering_fields = ["detected_at", "severity", "score"]

    @action(detail=True, methods=["post"], permission_classes=[IsAnalystOrAdmin])
    def acknowledge(self, request, pk=None):
        finding = self.get_object()
        finding.status = "investigating"
        finding.save(update_fields=["status", "updated_at"])
        return Response({"status": finding.status})

    @action(detail=True, methods=["post"], permission_classes=[IsAnalystOrAdmin])
    def resolve(self, request, pk=None):
        finding = self.get_object()
        finding.status = "resolved"
        finding.save(update_fields=["status", "updated_at"])
        return Response({"status": finding.status})


class ThreatDetectionViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = ThreatDetection.objects.all().select_related("finding", "asset", "organization")
    serializer_class = ThreatDetectionSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["title", "explanation"]
    ordering_fields = ["risk_score", "detected_at"]


class ModelPerformanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ModelPerformance.objects.all()
    serializer_class = ModelPerformanceSerializer
    permission_classes = [IsAuthenticated]


class CorrelationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=400)
        window = bounded_int(request.query_params.get("window", 60), 60, 5, 1440)
        minimum_signals = bounded_int(request.query_params.get("minimum_signals", 2), 2, 2, 10)
        limit = bounded_int(request.query_params.get("limit", 10), 10, 1, 50)
        groups = build_correlation_groups(organization, window, minimum_signals, limit)
        return Response(
            {
                "organization": organization.name,
                "window_minutes": window,
                "minimum_signals": minimum_signals,
                "group_count": len(groups),
                "groups": groups,
            }
        )


class ModelExplainabilityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, format=None):
        importances = model_feature_importance()
        performance = ModelPerformance.objects.order_by("-trained_at").first()
        return Response(
            {
                "model_name": "GridShield Event Classifier",
                "features": FEATURE_COLUMNS,
                "feature_importances": importances,
                "top_feature": importances[0]["feature"] if importances else None,
                "latest_performance": (
                    {
                        "accuracy": performance.accuracy,
                        "precision": performance.precision,
                        "recall": performance.recall,
                        "f1_score": performance.f1_score,
                        "dataset_size": performance.dataset_size,
                        "trained_at": performance.trained_at,
                    }
                    if performance
                    else None
                ),
            }
        )


class AnalysisView(APIView):
    permission_classes = [IsAnalystOrAdmin]
    throttle_classes = [AnalysisThrottle]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=400)
        counts = run_anomaly_analysis(organization)
        detections = run_threat_detection(organization)
        return Response({"analysis": counts, "detections_created": len(detections)})
