from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai.models import AnomalyFinding, ModelPerformance, ThreatDetection
from apps.ai.serializers import AnomalyFindingSerializer, ModelPerformanceSerializer, ThreatDetectionSerializer
from apps.ai.services import run_anomaly_analysis, run_threat_detection
from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization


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


class AnalysisView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=400)
        counts = run_anomaly_analysis(organization)
        detections = run_threat_detection(organization)
        return Response({"analysis": counts, "detections_created": len(detections)})
