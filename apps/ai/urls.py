from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.ai.views import (
    AnalysisView,
    AnomalyFindingViewSet,
    CorrelationView,
    ModelExplainabilityView,
    ModelPerformanceViewSet,
    ThreatDetectionViewSet,
)

router = DefaultRouter()
router.register("findings", AnomalyFindingViewSet, basename="anomaly-finding")
router.register("detections", ThreatDetectionViewSet, basename="threat-detection")
router.register("models", ModelPerformanceViewSet, basename="model-performance")

urlpatterns = [
    path("analyze/", AnalysisView.as_view(), name="ai-analyze"),
    path("explain/", ModelExplainabilityView.as_view(), name="ai-explain"),
    path("correlate/", CorrelationView.as_view(), name="ai-correlate"),
    path("", include(router.urls)),
]
