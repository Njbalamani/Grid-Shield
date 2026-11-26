from django.urls import path

from apps.dashboard.views import (
    AssetsView,
    DashboardView,
    FindingsView,
    GridShieldLoginView,
    GridShieldLogoutView,
    HealthView,
    HomeView,
    IncidentsView,
)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("login/", GridShieldLoginView.as_view(), name="login"),
    path("logout/", GridShieldLogoutView.as_view(), name="logout"),
    path("health/", HealthView.as_view(), name="health"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("dashboard/assets/", AssetsView.as_view(), name="dashboard-assets"),
    path("dashboard/findings/", FindingsView.as_view(), name="dashboard-findings"),
    path("dashboard/incidents/", IncidentsView.as_view(), name="dashboard-incidents"),
]
