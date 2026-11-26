from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.assets.views import AssetRelationshipViewSet, DeviceGroupViewSet, IndustrialAssetViewSet

router = DefaultRouter()
router.register("device-groups", DeviceGroupViewSet, basename="device-group")
router.register("assets", IndustrialAssetViewSet, basename="asset")
router.register("relationships", AssetRelationshipViewSet, basename="asset-relationship")

urlpatterns = [path("", include(router.urls))]
