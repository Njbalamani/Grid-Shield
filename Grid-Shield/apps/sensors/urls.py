from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sensors.views import SensorAnalysisView, SensorReadingViewSet, SensorSimulationView

router = DefaultRouter()
router.register("readings", SensorReadingViewSet, basename="sensor-reading")

urlpatterns = [
    path("simulate/", SensorSimulationView.as_view(), name="sensor-simulate"),
    path("analyze/", SensorAnalysisView.as_view(), name="sensor-analyze"),
    path("", include(router.urls)),
]
