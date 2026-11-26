from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.core.views import AuditLogViewSet

router = DefaultRouter()
router.register("audit-logs", AuditLogViewSet, basename="auditlog")

urlpatterns = [
    path("", include(router.urls)),
]
