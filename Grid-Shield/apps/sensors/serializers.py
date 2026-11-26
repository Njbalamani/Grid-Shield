from rest_framework import serializers

from apps.sensors.models import SensorReading


class SensorReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SensorReading
        fields = [
            "id",
            "organization",
            "asset",
            "metric",
            "value",
            "unit",
            "timestamp",
            "data_source",
            "is_simulated",
            "metadata",
        ]
        read_only_fields = ["is_simulated"]
