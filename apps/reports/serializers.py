from rest_framework import serializers

from apps.reports.models import Report


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            "id",
            "organization",
            "title",
            "kind",
            "format",
            "status",
            "created_by",
            "summary",
            "generated_at",
            "created_at",
        ]
        read_only_fields = ["generated_at", "created_at"]
