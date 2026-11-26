from rest_framework import serializers

from apps.network.models import NetworkEvent


class NetworkEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = NetworkEvent
        fields = [
            "id",
            "organization",
            "source_asset",
            "destination_asset",
            "protocol",
            "source_port",
            "destination_port",
            "bytes_sent",
            "bytes_received",
            "duration_ms",
            "timestamp",
            "data_source",
            "raw_data",
            "metadata",
        ]
