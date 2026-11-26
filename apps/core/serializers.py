from rest_framework import serializers

from apps.core.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, allow_null=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "username",
            "user",
            "action",
            "content_type_label",
            "object_id",
            "details",
            "ip_address",
            "created_at",
        )
        read_only_fields = fields
