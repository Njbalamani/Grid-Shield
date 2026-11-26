from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.mqtt.views import MQTTIngestView, MQTTMessageViewSet, MQTTSimulationView, MQTTSubscriptionViewSet, MQTTTopicActivityViewSet

router = DefaultRouter()
router.register("messages", MQTTMessageViewSet, basename="mqtt-message")
router.register("topics", MQTTTopicActivityViewSet, basename="mqtt-topic-activity")
router.register("subscriptions", MQTTSubscriptionViewSet, basename="mqtt-subscription")

urlpatterns = [
    path("ingest/", MQTTIngestView.as_view(), name="mqtt-ingest"),
    path("simulate/", MQTTSimulationView.as_view(), name="mqtt-simulate"),
    path("", include(router.urls)),
]
