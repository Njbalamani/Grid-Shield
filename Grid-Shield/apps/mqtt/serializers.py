from rest_framework import serializers

from apps.mqtt.models import MQTTMessage, MQTTSubscription, MQTTTopicActivity


class MQTTMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = MQTTMessage
        fields = [
            "id",
            "organization",
            "asset",
            "topic",
            "payload",
            "payload_text",
            "qos",
            "retained",
            "broker",
            "received_at",
            "data_source",
            "is_authorized",
            "metadata",
        ]


class MQTTTopicActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = MQTTTopicActivity
        fields = [
            "id",
            "organization",
            "topic",
            "message_count",
            "baseline_rate",
            "current_rate",
            "anomaly_score",
            "last_seen",
            "metadata",
            "updated_at",
        ]


class MQTTSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MQTTSubscription
        fields = ["id", "organization", "topic", "enabled", "created_at"]
        read_only_fields = ["created_at"]
