from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.sensors.models import SensorReading
from apps.sensors.serializers import SensorReadingSerializer
from apps.sensors.services import analyze_sensor_anomalies, generate_simulated_readings


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class SensorReadingViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = SensorReading.objects.all().select_related("asset", "organization")
    serializer_class = SensorReadingSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["metric", "unit"]
    ordering_fields = ["timestamp", "value"]

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def metrics(self, request):
        organization = request_organization(request)
        values = SensorReading.objects.filter(organization=organization).values_list("metric", flat=True).distinct() if organization else []
        return Response({"metrics": list(values)})


class SensorSimulationView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        hours = int(request.data.get("hours", 24))
        interval = int(request.data.get("interval_minutes", 15))
        count = generate_simulated_readings(organization, hours=hours, interval_minutes=interval)
        return Response({"readings_created": count, "mode": "simulation"})


class SensorAnalysisView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        findings = analyze_sensor_anomalies(organization)
        return Response({"findings_created": len(findings)})
