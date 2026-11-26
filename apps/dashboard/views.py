from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.http import JsonResponse
from django.views.generic import TemplateView

from apps.ai.models import AnomalyFinding
from apps.assets.models import IndustrialAsset
from apps.core.utils import request_organization
from apps.dashboard.services import get_dashboard_context
from apps.incidents.models import SecurityIncident

DASHBOARD_JSON_KEYS = (
    "mode",
    "total_assets",
    "active_simulated_devices",
    "sensor_anomalies",
    "suspicious_communications",
    "critical_incidents",
    "device_health",
    "recent_alerts",
    "sensor_trend",
    "scada_timeline",
    "mqtt_topics",
    "findings_by_kind",
    "recent_incidents",
    "model_performance",
    "asset_graph",
    "organization_name",
    "threat_detections",
    "network_events_24h",
    "reports",
)


class HomeView(TemplateView):
    template_name = "home.html"


class GridShieldLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True


class GridShieldLogoutView(LogoutView):
    next_page = "/"


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(get_dashboard_context(self.request))
        context["gridshield_data"] = {key: context[key] for key in DASHBOARD_JSON_KEYS if key in context}
        return context


class AssetsView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/assets.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organization = request_organization(self.request)
        assets = IndustrialAsset.objects.filter(organization=organization).select_related("device_group") if organization else []
        context["assets"] = assets
        return context


class FindingsView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/findings.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organization = request_organization(self.request)
        findings = AnomalyFinding.objects.filter(organization=organization).select_related("asset") if organization else []
        context["findings"] = findings
        return context


class IncidentsView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/incidents.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        organization = request_organization(self.request)
        incidents = SecurityIncident.objects.filter(organization=organization).select_related("asset", "finding") if organization else []
        context["incidents"] = incidents
        return context


class HealthView(TemplateView):
    def get(self, request, *args, **kwargs):
        organization = request_organization(request)
        data = {
            "status": "ok",
            "mode": settings.GRIDSHIELD_MODE,
            "mqtt_live_enabled": settings.GRIDSHIELD_ENABLE_MQTT,
            "organization": organization.name if organization else None,
            "assets": IndustrialAsset.objects.filter(organization=organization).count() if organization else 0,
            "open_findings": AnomalyFinding.objects.filter(organization=organization, status__in=["open", "investigating"]).count()
            if organization
            else 0,
            "open_incidents": SecurityIncident.objects.filter(organization=organization, status__in=["new", "assigned", "investigating"]).count()
            if organization
            else 0,
        }
        return JsonResponse(data)
