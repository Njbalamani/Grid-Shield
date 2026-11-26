from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.incidents.views import IncidentAssignmentViewSet, IncidentCreateView, IncidentNoteViewSet, SecurityIncidentViewSet

router = DefaultRouter()
router.register("incidents", SecurityIncidentViewSet, basename="security-incident")
router.register("assignments", IncidentAssignmentViewSet, basename="incident-assignment")
router.register("notes", IncidentNoteViewSet, basename="incident-note")

urlpatterns = [
    path("create/", IncidentCreateView.as_view(), name="incident-create"),
    path("", include(router.urls)),
]
