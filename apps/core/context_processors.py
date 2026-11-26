from django.conf import settings


def gridshield_settings(request):
    return {
        "gridshield_mode": getattr(settings, "GRIDSHIELD_MODE", "simulation"),
        "mqtt_enabled": getattr(settings, "GRIDSHIELD_ENABLE_MQTT", False),
        "authorized_topics": getattr(settings, "GRIDSHIELD_MQTT_TOPICS", []),
    }
