from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.network.views import NetworkAnalysisView, NetworkEventViewSet, NetworkIngestView, NetworkSimulationView

router = DefaultRouter()
router.register("events", NetworkEventViewSet, basename="network-event")

urlpatterns = [
    path("ingest/", NetworkIngestView.as_view(), name="network-ingest"),
    path("simulate/", NetworkSimulationView.as_view(), name="network-simulate"),
    path("analyze/", NetworkAnalysisView.as_view(), name="network-analyze"),
    path("", include(router.urls)),
]
