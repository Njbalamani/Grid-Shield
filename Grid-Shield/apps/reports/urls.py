from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.reports.views import ReportGenerateView, ReportViewSet

router = DefaultRouter()
router.register("reports", ReportViewSet, basename="report")

urlpatterns = [
    path("generate/", ReportGenerateView.as_view(), name="report-generate"),
    path("", include(router.urls)),
]
