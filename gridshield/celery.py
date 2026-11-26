import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "gridshield.settings")

app = Celery("gridshield")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks(["apps.accounts", "apps.core", "apps.assets", "apps.scada", "apps.mqtt", "apps.sensors", "apps.network", "apps.ai", "apps.incidents", "apps.reports", "apps.dashboard"])
