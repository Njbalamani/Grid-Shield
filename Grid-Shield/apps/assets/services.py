import uuid

from django.db.models import Count

from apps.assets.models import AssetRelationship, DeviceGroup, IndustrialAsset


def create_device_group(organization, name, category, zone="", description="", parent=None):
    slug = name.lower().strip().replace(" ", "-").replace("_", "-")
    group, _ = DeviceGroup.objects.get_or_create(
        organization=organization,
        name=name,
        defaults={
            "slug": slug,
            "category": category,
            "zone": zone,
            "description": description,
            "parent": parent,
        },
    )
    return group


def create_asset(organization, name, asset_type, **kwargs):
    asset_id = kwargs.pop("asset_id", None) or f"GS-{asset_type.upper()[:3]}-{uuid.uuid4().hex[:10].upper()}"
    defaults = {
        "name": name,
        "asset_type": asset_type,
        "data_source": kwargs.pop("data_source", "simulation"),
        "is_simulated": kwargs.pop("is_simulated", True),
    }
    defaults.update(kwargs)
    asset, _ = IndustrialAsset.objects.update_or_create(
        asset_id=asset_id,
        defaults={"organization": organization, **defaults},
    )
    return asset


def add_relationship(source, target, relationship_type, evidence=None):
    relationship, _ = AssetRelationship.objects.get_or_create(
        source=source,
        target=target,
        relationship_type=relationship_type,
        defaults={"evidence": evidence or {}},
    )
    return relationship


def relationship_graph(organization):
    assets = IndustrialAsset.objects.filter(organization=organization).select_related("device_group")
    nodes = [
        {
            "id": asset.pk,
            "asset_id": asset.asset_id,
            "name": asset.name,
            "type": asset.asset_type,
            "health": asset.health_status,
            "zone": asset.zone,
            "x": asset.position_x,
            "y": asset.position_y,
            "z": asset.position_z,
        }
        for asset in assets
    ]
    edges = [
        {
            "source": item.source_id,
            "target": item.target_id,
            "type": item.relationship_type,
        }
        for item in AssetRelationship.objects.filter(source__organization=organization).select_related("source", "target")
    ]
    return {"nodes": nodes, "edges": edges}


def health_summary(organization):
    rows = IndustrialAsset.objects.filter(organization=organization).values("health_status").annotate(count=Count("id"))
    return {row["health_status"]: row["count"] for row in rows}
