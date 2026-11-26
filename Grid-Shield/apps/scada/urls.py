from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.scada.views import SCADAEventViewSet, SCADAImportViewSet, SCADAIngestView

router = DefaultRouter()
router.register("events", SCADAEventViewSet, basename="scada-event")
router.register("imports", SCADAImportViewSet, basename="scada-import")

urlpatterns = [
    path("ingest/", SCADAIngestView.as_view(), name="scada-ingest"),
    path("", include(router.urls)),
]
