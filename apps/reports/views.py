from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.reports.models import Report
from apps.reports.serializers import ReportSerializer
from apps.reports.services import generate_report


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class ReportViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = Report.objects.all().select_related("organization", "created_by")
    serializer_class = ReportSerializer
    permission_classes = [IsViewerOrReadOnly]
    ordering_fields = ["created_at", "title"]

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def download(self, request, pk=None):
        report = self.get_object()
        content_type = "application/json" if report.format == "json" else "text/csv"
        extension = "json" if report.format == "json" else "csv"
        response = HttpResponse(report.content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="gridshield-report-{report.pk}.{extension}"'
        return response


class ReportGenerateView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        title = str(request.data.get("title", "GridShield Report")).strip()
        report = generate_report(
            organization=organization,
            title=title,
            kind=request.data.get("kind", "overview"),
            report_format=request.data.get("format", "json"),
            created_by=request.user,
        )
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)
