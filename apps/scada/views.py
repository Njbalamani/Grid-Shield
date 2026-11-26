from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.scada.models import SCADAEvent, SCADAImport
from apps.scada.serializers import SCADAEventSerializer, SCADAImportSerializer
from apps.scada.services import ingest_scada_text


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class SCADAEventViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = SCADAEvent.objects.all().select_related("asset", "organization")
    serializer_class = SCADAEventSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["event_id", "message", "event_type"]
    ordering_fields = ["timestamp", "severity"]


class SCADAImportViewSet(OrganizationScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = SCADAImport.objects.all().select_related("organization", "imported_by")
    serializer_class = SCADAImportSerializer
    permission_classes = [IsAuthenticated]


class SCADAIngestView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)

        uploaded = request.FILES.get("file")
        text = request.data.get("text", "")
        file_name = "inline-log.txt"
        if uploaded:
            if uploaded.size > settings.GRIDSHIELD_MAX_UPLOAD_MB * 1024 * 1024:
                return Response({"detail": "Uploaded log is too large."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
            file_name = uploaded.name
            text = uploaded.read().decode("utf-8", errors="replace")
        if not str(text).strip():
            return Response({"detail": "Provide text or a file."}, status=status.HTTP_400_BAD_REQUEST)

        result = ingest_scada_text(
            organization=organization,
            text=text,
            file_name=file_name,
            imported_by=request.user,
            source="import",
        )
        return Response(result, status=status.HTTP_201_CREATED)
