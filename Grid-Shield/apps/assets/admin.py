from django.contrib import admin

from apps.assets.models import AssetRelationship, DeviceGroup, IndustrialAsset


@admin.register(DeviceGroup)
class DeviceGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "category", "zone", "parent", "created_at")
    list_filter = ("category", "zone", "organization")
    search_fields = ("name", "slug", "zone")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "updated_at")


@admin.register(IndustrialAsset)
class IndustrialAssetAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "asset_id",
        "asset_type",
        "organization",
        "zone",
        "protocol",
        "health_status",
        "is_active",
        "data_source",
    )
    list_filter = ("asset_type", "zone", "protocol", "health_status", "is_active", "data_source", "organization")
    search_fields = ("name", "asset_id", "vendor", "model", "location")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at", "updated_at")


@admin.register(AssetRelationship)
class AssetRelationshipAdmin(admin.ModelAdmin):
    list_display = ("source", "relationship_type", "target", "created_at")
    list_filter = ("relationship_type",)
    search_fields = ("source__name", "target__name", "source__asset_id", "target__asset_id")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
