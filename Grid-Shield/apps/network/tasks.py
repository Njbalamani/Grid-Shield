from celery import shared_task

from apps.core.models import Organization
from apps.network.services import analyze_network_events, simulate_network_traffic


@shared_task
def simulate_network_traffic_task(organization_id, count=50):
    organization = Organization.objects.get(pk=organization_id)
    return simulate_network_traffic(organization, count=count, include_anomaly=True)


@shared_task
def analyze_network_events_task(organization_id):
    organization = Organization.objects.get(pk=organization_id)
    return len(analyze_network_events(organization))
