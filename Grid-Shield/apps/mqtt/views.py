from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.mqtt.models import MQTTMessage, MQTTSubscription, MQTTTopicActivity
from apps.mqtt.serializers import MQTTMessageSerializer, MQTTSubscriptionSerializer, MQTTTopicActivitySerializer
from apps.mqtt.services import configured_topics, ingest_mqtt_message, simulate_mqtt_traffic


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class MQTTMessageViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = MQTTMessage.objects.all().select_related("asset", "organization")
    serializer_class = MQTTMessageSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["topic", "payload_text"]
    ordering_fields = ["received_at"]


class MQTTTopicActivityViewSet(OrganizationScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = MQTTTopicActivity.objects.all()
    serializer_class = MQTTTopicActivitySerializer
    permission_classes = [IsAuthenticated]


class MQTTSubscriptionViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = MQTTSubscription.objects.all()
    serializer_class = MQTTSubscriptionSerializer
    permission_classes = [IsViewerOrReadOnly]


class MQTTIngestView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        topic = request.data.get("topic", "")
        if not topic:
            return Response({"detail": "Topic is required."}, status=status.HTTP_400_BAD_REQUEST)
        message = ingest_mqtt_message(
            organization=organization,
            topic=topic,
            payload=request.data.get("payload", {}),
            broker=request.data.get("broker", ""),
            qos=int(request.data.get("qos", 0)),
            retained=bool(request.data.get("retained", False)),
            data_source="import",
        )
        return Response({"id": message.pk, "is_authorized": message.is_authorized}, status=status.HTTP_201_CREATED)


class MQTTSimulationView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        count = int(request.data.get("count", 20))
        created = simulate_mqtt_traffic(
            organization,
            count=count,
            include_anomaly=bool(request.data.get("include_anomaly", False)),
        )
        return Response({"messages_created": created, "topics": configured_topics(organization), "mode": "simulation"})
