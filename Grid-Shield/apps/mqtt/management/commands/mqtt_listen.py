from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.models import Organization
from apps.mqtt.services import configured_topics, ingest_mqtt_message


class Command(BaseCommand):
    help = "Subscribe to authorized MQTT topics in read-only monitoring mode."

    def add_arguments(self, parser):
        parser.add_argument("--organization", type=int, required=False)

    def handle(self, *args, **options):
        if not settings.GRIDSHIELD_ENABLE_MQTT:
            raise CommandError("Read-only MQTT monitoring is disabled. Set GRIDSHIELD_ENABLE_MQTT=true to enable it.")
        try:
            import paho.mqtt.client as mqtt
        except ImportError as exc:
            raise CommandError("paho-mqtt is required for live monitoring.") from exc

        organization = Organization.objects.filter(pk=options["organization"]).first() if options["organization"] else Organization.objects.first()
        if not organization:
            raise CommandError("Create an organization before starting the MQTT listener.")

        topics = configured_topics(organization)
        try:
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=settings.GRIDSHIELD_MQTT_CLIENT_ID, clean_session=True)
        except AttributeError:
            client = mqtt.Client(client_id=settings.GRIDSHIELD_MQTT_CLIENT_ID, clean_session=True)

        def on_connect(mqtt_client, userdata, flags, reason_code, *extra):
            for topic in topics:
                mqtt_client.subscribe(topic, qos=0)
            self.stdout.write(self.style.SUCCESS(f"Subscribed to {len(topics)} authorized topics in read-only mode."))

        def on_message(mqtt_client, userdata, message):
            try:
                ingest_mqtt_message(
                    organization=organization,
                    topic=message.topic,
                    payload=message.payload.decode("utf-8", errors="replace"),
                    broker=settings.GRIDSHIELD_MQTT_BROKER_HOST,
                    qos=message.qos,
                    retained=message.retain,
                    data_source="mqtt_live",
                )
            except Exception as exc:
                self.stderr.write(f"Rejected MQTT message on {message.topic}: {exc}")

        client.on_connect = on_connect
        client.on_message = on_message
        if settings.GRIDSHIELD_MQTT_USERNAME:
            client.username_pw_set(settings.GRIDSHIELD_MQTT_USERNAME, settings.GRIDSHIELD_MQTT_PASSWORD or None)
        if settings.GRIDSHIELD_MQTT_TLS:
            client.tls_set()
        client.connect(settings.GRIDSHIELD_MQTT_BROKER_HOST, settings.GRIDSHIELD_MQTT_BROKER_PORT, keepalive=60)
        client.loop_forever()
