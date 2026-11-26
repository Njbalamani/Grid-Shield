from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.network.models import NetworkEvent
from apps.network.serializers import NetworkEventSerializer
from apps.network.services import analyze_network_events, ingest_network_event, simulate_network_traffic


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class NetworkEventViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = NetworkEvent.objects.all().select_related("source_asset", "destination_asset", "organization")
    serializer_class = NetworkEventSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["protocol", "raw_data"]
    ordering_fields = ["timestamp", "bytes_sent", "bytes_received"]


class NetworkIngestView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        records = request.data.get("records")
        if not isinstance(records, list):
            records = [request.data]
        created = 0
        for record in records:
            try:
                ingest_network_event(organization, record, data_source="import")
                created += 1
            except ValueError:
                continue
        return Response({"events_created": created}, status=status.HTTP_201_CREATED)


class NetworkSimulationView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        count = int(request.data.get("count", 50))
        created = simulate_network_traffic(
            organization,
            count=count,
            include_anomaly=bool(request.data.get("include_anomaly", False)),
        )
        return Response({"events_created": created, "mode": "simulation"})


class NetworkAnalysisView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"findings_created": len(analyze_network_events(organization))})
