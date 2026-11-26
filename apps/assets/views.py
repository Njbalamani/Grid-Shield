from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.assets.models import AssetRelationship, DeviceGroup, IndustrialAsset
from apps.assets.serializers import AssetRelationshipSerializer, DeviceGroupSerializer, IndustrialAssetSerializer
from apps.assets.risk import asset_risk
from apps.assets.services import health_summary, relationship_graph
from apps.core.permissions import IsViewerOrReadOnly


class OrganizationScopedMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(organization=user.organization)
        return queryset


class DeviceGroupViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = DeviceGroup.objects.all().select_related("organization", "parent")
    serializer_class = DeviceGroupSerializer
    permission_classes = [IsViewerOrReadOnly]


class IndustrialAssetViewSet(OrganizationScopedMixin, viewsets.ModelViewSet):
    queryset = IndustrialAsset.objects.all().select_related("organization", "device_group")
    serializer_class = IndustrialAssetSerializer
    permission_classes = [IsViewerOrReadOnly]
    search_fields = ["name", "asset_id", "zone", "vendor"]
    ordering_fields = ["name", "health_status", "created_at", "last_seen"]

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def summary(self, request):
        organization = request.user.organization if request.user.role != "admin" and request.user.organization_id else None
        queryset = IndustrialAsset.objects.all()
        if organization:
            queryset = queryset.filter(organization=organization)
        return Response(
            {
                "total": queryset.count(),
                "active": queryset.filter(is_active=True).count(),
                "simulated": queryset.filter(is_simulated=True).count(),
                "health": health_summary(organization) if organization else health_summary(queryset.first().organization) if queryset.exists() else {},
            }
        )

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated], url_path="risk")
    def risk(self, request):
        assets = self.get_queryset()[:100]
        scores = [asset_risk(asset) for asset in assets]
        return Response({"count": len(scores), "assets": scores})

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def graph(self, request):
        organization = request.user.organization if request.user.role != "admin" and request.user.organization_id else None
        if not organization:
            organization = IndustrialAsset.objects.select_related("organization").first()
            organization = organization.organization if organization else None
        return Response(relationship_graph(organization) if organization else {"nodes": [], "edges": []})


class AssetRelationshipViewSet(viewsets.ModelViewSet):
    queryset = AssetRelationship.objects.all().select_related("source", "target")
    serializer_class = AssetRelationshipSerializer
    permission_classes = [IsViewerOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role != "admin" and user.organization_id:
            queryset = queryset.filter(source__organization=user.organization)
        return queryset
