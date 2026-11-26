from rest_framework import serializers

from apps.incidents.models import IncidentAssignment, IncidentNote, SecurityIncident


class SecurityIncidentSerializer(serializers.ModelSerializer):
    assigned_to = serializers.SerializerMethodField()

    class Meta:
        model = SecurityIncident
        fields = [
            "id",
            "organization",
            "title",
            "description",
            "severity",
            "status",
            "category",
            "asset",
            "finding",
            "detection",
            "created_by",
            "assigned_to",
            "recommendations",
            "created_at",
            "updated_at",
            "resolved_at",
        ]
        read_only_fields = ["created_at", "updated_at", "resolved_at"]

    def get_assigned_to(self, obj):
        assignment = obj.assignments.filter(active=True).select_related("assigned_to").first()
        return assignment.assigned_to.username if assignment and assignment.assigned_to else None


class IncidentAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentAssignment
        fields = ["id", "incident", "assigned_to", "assigned_by", "active", "notes", "assigned_at"]
        read_only_fields = ["assigned_at"]


class IncidentNoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentNote
        fields = ["id", "incident", "author", "note", "created_at"]
        read_only_fields = ["created_at"]
