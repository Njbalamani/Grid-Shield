from rest_framework import serializers

from apps.assets.models import AssetRelationship, DeviceGroup, IndustrialAsset


class DeviceGroupSerializer(serializers.ModelSerializer):
    asset_count = serializers.IntegerField(source="assets.count", read_only=True)

    class Meta:
        model = DeviceGroup
        fields = [
            "id",
            "organization",
            "name",
            "slug",
            "category",
            "zone",
            "description",
            "parent",
            "asset_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class IndustrialAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = IndustrialAsset
        fields = [
            "id",
            "organization",
            "device_group",
            "name",
            "asset_id",
            "asset_type",
            "vendor",
            "model",
            "firmware",
            "ip_address",
            "mac_address",
            "location",
            "zone",
            "protocol",
            "health_status",
            "is_active",
            "is_simulated",
            "data_source",
            "last_seen",
            "position_x",
            "position_y",
            "position_z",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class AssetRelationshipSerializer(serializers.ModelSerializer):
    source_name = serializers.CharField(source="source.name", read_only=True)
    target_name = serializers.CharField(source="target.name", read_only=True)

    class Meta:
        model = AssetRelationship
        fields = ["id", "source", "target", "source_name", "target_name", "relationship_type", "evidence", "created_at"]
        read_only_fields = ["created_at"]
