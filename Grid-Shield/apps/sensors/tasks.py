from celery import shared_task

from apps.core.models import Organization
from apps.sensors.services import analyze_sensor_anomalies, generate_simulated_readings


@shared_task
def generate_sensor_data_task(organization_id, hours=24, interval_minutes=15):
    organization = Organization.objects.get(pk=organization_id)
    return generate_simulated_readings(organization, hours=hours, interval_minutes=interval_minutes)


@shared_task
def analyze_sensor_data_task(organization_id):
    organization = Organization.objects.get(pk=organization_id)
    return len(analyze_sensor_anomalies(organization))
