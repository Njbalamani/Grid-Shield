from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAnalystOrAdmin, IsViewerOrReadOnly
from apps.core.utils import request_organization
from apps.incidents.models import IncidentAssignment, IncidentNote, SecurityIncident
from apps.incidents.serializers import IncidentAssignmentSerializer, IncidentNoteSerializer, SecurityIncidentSerializer
from apps.incidents.services import add_incident_note, assign_incident, create_incident, resolve_incident

User = get_user_model()


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class SecurityIncidentViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = SecurityIncident.objects.all().select_related("asset", "finding", "detection", "organization")
    serializer_class = SecurityIncidentSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["title", "description", "category"]
    ordering_fields = ["severity", "status", "created_at"]

    @action(detail=True, methods=["post"], permission_classes=[IsAnalystOrAdmin])
    def assign(self, request, pk=None):
        incident = self.get_object()
        user_id = request.data.get("user_id")
        user = User.objects.filter(pk=user_id).first()
        if not user:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        assignment = assign_incident(incident, user, assigned_by=request.user, notes=request.data.get("notes", ""))
        return Response({"assignment": IncidentAssignmentSerializer(assignment).data, "status": incident.status})

    @action(detail=True, methods=["post"], permission_classes=[IsAnalystOrAdmin])
    def note(self, request, pk=None):
        incident = self.get_object()
        note = str(request.data.get("note", "")).strip()
        if not note:
            return Response({"detail": "Note is required."}, status=status.HTTP_400_BAD_REQUEST)
        record = add_incident_note(incident, request.user, note)
        return Response({"note": IncidentNoteSerializer(record).data})

    @action(detail=True, methods=["post"], permission_classes=[IsAnalystOrAdmin])
    def resolve(self, request, pk=None):
        incident = self.get_object()
        resolve_incident(incident, request.user)
        return Response({"status": incident.status, "resolved_at": incident.resolved_at})


class IncidentAssignmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = IncidentAssignment.objects.all().select_related("incident", "assigned_to", "assigned_by")
    serializer_class = IncidentAssignmentSerializer
    permission_classes = [IsAuthenticated]


class IncidentNoteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = IncidentNote.objects.all().select_related("incident", "author")
    serializer_class = IncidentNoteSerializer
    permission_classes = [IsAuthenticated]


class IncidentCreateView(APIView):
    permission_classes = [IsAnalystOrAdmin]

    def post(self, request):
        organization = request_organization(request)
        if not organization:
            return Response({"detail": "Organization not found."}, status=status.HTTP_400_BAD_REQUEST)
        title = str(request.data.get("title", "")).strip()
        if not title:
            return Response({"detail": "Title is required."}, status=status.HTTP_400_BAD_REQUEST)
        incident = create_incident(
            organization=organization,
            title=title,
            description=request.data.get("description", ""),
            severity=request.data.get("severity", "medium"),
            category=request.data.get("category", "unknown"),
            created_by=request.user,
        )
        return Response(SecurityIncidentSerializer(incident).data, status=status.HTTP_201_CREATED)
