from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai.models import AnomalyFinding
from apps.assets.models import IndustrialAsset
from apps.core.models import AuditLog
from apps.core.permissions import IsAdmin
from apps.core.serializers import AuditLogSerializer
from apps.core.utils import request_organization
from apps.incidents.models import SecurityIncident
from apps.mqtt.models import MQTTMessage
from apps.reports.models import Report
from apps.scada.models import SCADAEvent


class APIRootView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, format=None):
        return Response(
            {
                "name": "GridShield REST API",
                "version": "1.0",
                "mode": settings.GRIDSHIELD_MODE,
                "endpoints": {
                    "accounts": "/api/accounts/",
                    "core": "/api/core/",
                    "assets": "/api/assets/",
                    "scada": "/api/scada/",
                    "mqtt": "/api/mqtt/",
                    "sensors": "/api/sensors/",
                    "network": "/api/network/",
                    "ai": "/api/ai/",
                    "incidents": "/api/incidents/",
                    "reports": "/api/reports/",
                    "health": "/health/",
                    "search": "/api/search/",
                    "schema": "/api/schema/",
                },
            }
        )


class GlobalSearchView(APIView):
    def get(self, request, format=None):
        query = str(request.query_params.get("q", "")).strip()
        if len(query) < 2:
            return Response({"detail": "Search query must contain at least 2 characters."}, status=400)
        try:
            limit = int(request.query_params.get("limit", 10))
        except (TypeError, ValueError):
            limit = 10
        limit = max(1, min(limit, 50))

        organization = request_organization(request)
        results = {
            "assets": [],
            "findings": [],
            "incidents": [],
            "reports": [],
            "scada_events": [],
            "mqtt_messages": [],
        }
        if organization is None:
            return Response({"query": query, "organization": None, "limit": limit, "results": results})

        for asset in (
            IndustrialAsset.objects.filter(organization=organization)
            .filter(Q(name__icontains=query) | Q(asset_id__icontains=query) | Q(zone__icontains=query) | Q(vendor__icontains=query))
            .order_by("name")[:limit]
        ):
            results["assets"].append(
                {
                    "id": asset.pk,
                    "name": asset.name,
                    "detail": asset.asset_id,
                    "path": f"/api/assets/assets/{asset.pk}/",
                }
            )

        for finding in (
            AnomalyFinding.objects.filter(organization=organization)
            .filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(detector__icontains=query))
            .order_by("-detected_at")[:limit]
        ):
            results["findings"].append(
                {
                    "id": finding.pk,
                    "name": finding.title,
                    "detail": finding.severity,
                    "path": f"/api/ai/findings/{finding.pk}/",
                }
            )

        for incident in (
            SecurityIncident.objects.filter(organization=organization)
            .filter(Q(title__icontains=query) | Q(description__icontains=query) | Q(category__icontains=query))
            .order_by("-created_at")[:limit]
        ):
            results["incidents"].append(
                {
                    "id": incident.pk,
                    "name": incident.title,
                    "detail": incident.status,
                    "path": f"/api/incidents/incidents/{incident.pk}/",
                }
            )

        for report in (
            Report.objects.filter(organization=organization)
            .filter(Q(title__icontains=query) | Q(kind__icontains=query))
            .order_by("-created_at")[:limit]
        ):
            results["reports"].append(
                {
                    "id": report.pk,
                    "name": report.title,
                    "detail": report.kind,
                    "path": f"/api/reports/reports/{report.pk}/",
                }
            )

        for event in (
            SCADAEvent.objects.filter(organization=organization)
            .filter(Q(event_id__icontains=query) | Q(message__icontains=query) | Q(event_type__icontains=query))
            .order_by("-timestamp")[:limit]
        ):
            results["scada_events"].append(
                {
                    "id": event.pk,
                    "name": event.event_id or event.event_type,
                    "detail": event.severity,
                    "path": f"/api/scada/events/{event.pk}/",
                }
            )

        for message in (
            MQTTMessage.objects.filter(organization=organization)
            .filter(Q(topic__icontains=query) | Q(payload_text__icontains=query))
            .order_by("-received_at")[:limit]
        ):
            results["mqtt_messages"].append(
                {
                    "id": message.pk,
                    "name": message.topic,
                    "detail": "authorized" if message.is_authorized else "unauthorized",
                    "path": f"/api/mqtt/messages/{message.pk}/",
                }
            )

        return Response({"query": query, "organization": organization.name, "limit": limit, "results": results})


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdmin]
    search_fields = ("action", "content_type_label", "object_id", "user__username")
    ordering_fields = ("created_at", "action", "content_type_label", "object_id")
    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        action = params.get("action")
        content_type_label = params.get("content_type_label")
        user_id = params.get("user")
        if action:
            queryset = queryset.filter(action=action)
        if content_type_label:
            queryset = queryset.filter(content_type_label=content_type_label)
        if user_id:
            try:
                queryset = queryset.filter(user_id=int(user_id))
            except ValueError:
                return queryset.none()
        for key, lookup in (("date_from", "created_at__gte"), ("date_to", "created_at__lte")):
            raw_value = params.get(key)
            if not raw_value:
                continue
            parsed = parse_datetime(raw_value)
            if parsed is None:
                return queryset.none()
            if timezone.is_naive(parsed):
                parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
            queryset = queryset.filter(**{lookup: parsed})
        return queryset
