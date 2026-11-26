from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.models import AuditLog
from apps.core.permissions import IsAdmin
from apps.core.serializers import AuditLogSerializer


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
                },
            }
        )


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
