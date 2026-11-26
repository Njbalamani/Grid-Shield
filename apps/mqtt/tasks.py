from celery import shared_task

from apps.core.models import Organization
from apps.mqtt.services import analyze_mqtt_activity, simulate_mqtt_traffic


@shared_task
def simulate_mqtt_traffic_task(organization_id, count=20):
    organization = Organization.objects.get(pk=organization_id)
    return simulate_mqtt_traffic(organization, count=count, include_anomaly=True)


@shared_task
def analyze_mqtt_activity_task(organization_id):
    organization = Organization.objects.get(pk=organization_id)
    return len(analyze_mqtt_activity(organization))
