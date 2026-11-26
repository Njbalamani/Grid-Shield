from celery import shared_task

from apps.core.models import Organization
from apps.scada.services import analyze_scada_events


@shared_task
def analyze_scada_task(organization_id):
    organization = Organization.objects.get(pk=organization_id)
    return len(analyze_scada_events(organization))
