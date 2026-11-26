from rest_framework import serializers

from apps.scada.models import SCADAEvent, SCADAImport


class SCADAEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = SCADAEvent
        fields = [
            "id",
            "organization",
            "asset",
            "event_id",
            "timestamp",
            "event_type",
            "severity",
            "value",
            "message",
            "raw_data",
            "source",
            "data_source",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class SCADAImportSerializer(serializers.ModelSerializer):
    class Meta:
        model = SCADAImport
        fields = [
            "id",
            "organization",
            "file_name",
            "source_type",
            "imported_by",
            "records_count",
            "anomalies_count",
            "status",
            "summary",
            "created_at",
        ]
        read_only_fields = ["created_at"]
