from django.contrib import admin

from apps.mqtt.models import MQTTMessage, MQTTSubscription, MQTTTopicActivity


@admin.register(MQTTMessage)
class MQTTMessageAdmin(admin.ModelAdmin):
    list_display = ("received_at", "topic", "asset", "is_authorized", "qos", "retained", "data_source", "organization")
    list_filter = ("is_authorized", "qos", "retained", "data_source", "organization")
    search_fields = ("topic", "broker", "asset__name", "asset__asset_id")
    date_hierarchy = "received_at"


@admin.register(MQTTTopicActivity)
class MQTTTopicActivityAdmin(admin.ModelAdmin):
    list_display = ("topic", "organization", "message_count", "current_rate", "baseline_rate", "anomaly_score", "last_seen")
    list_filter = ("organization",)
    search_fields = ("topic",)


@admin.register(MQTTSubscription)
class MQTTSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("topic", "organization", "enabled", "created_at")
    list_filter = ("enabled", "organization")
    search_fields = ("topic",)
    date_hierarchy = "created_at"
