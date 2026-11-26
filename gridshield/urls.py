from django.contrib import admin
from django.urls import include, path

from apps.core.views import APIRootView, GlobalSearchView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", APIRootView.as_view(), name="api-root"),
    path("api/search/", GlobalSearchView.as_view(), name="api-search"),
    path("api-auth/", include("rest_framework.urls")),
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/core/", include("apps.core.urls")),
    path("api/assets/", include("apps.assets.urls")),
    path("api/scada/", include("apps.scada.urls")),
    path("api/mqtt/", include("apps.mqtt.urls")),
    path("api/sensors/", include("apps.sensors.urls")),
    path("api/network/", include("apps.network.urls")),
    path("api/ai/", include("apps.ai.urls")),
    path("api/incidents/", include("apps.incidents.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("", include("apps.dashboard.urls")),
]
