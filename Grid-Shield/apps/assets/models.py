from django.db import models


class DeviceGroup(models.Model):
    CATEGORY_CHOICES = [
        ("plc", "PLC"),
        ("rtu", "RTU"),
        ("hmi", "HMI"),
        ("sensor", "Sensor"),
        ("gateway", "Gateway"),
        ("scada_server", "SCADA Server"),
        ("network", "Network"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="device_groups")
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=120)
    category = models.CharField(max_length=24, choices=CATEGORY_CHOICES, db_index=True)
    zone = models.CharField(max_length=120, blank=True, db_index=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["organization", "name"], name="gridshield_group_org_name_unique")]
        indexes = [models.Index(fields=["organization", "category"]), models.Index(fields=["zone"])]


class IndustrialAsset(models.Model):
    ASSET_TYPE_CHOICES = [
        ("plc", "PLC"),
        ("rtu", "RTU"),
        ("hmi", "HMI"),
        ("sensor", "Sensor"),
        ("gateway", "Gateway"),
        ("scada_server", "SCADA Server"),
    ]
    PROTOCOL_CHOICES = [
        ("modbus", "Modbus"),
        ("mqtt", "MQTT"),
        ("opcua", "OPC UA"),
        ("s7", "S7"),
        ("ethernet_ip", "EtherNet/IP"),
        ("dnp3", "DNP3"),
    ]
    HEALTH_CHOICES = [
        ("healthy", "Healthy"),
        ("warning", "Warning"),
        ("critical", "Critical"),
        ("offline", "Offline"),
        ("unknown", "Unknown"),
    ]
    SOURCE_CHOICES = [
        ("simulation", "Simulation"),
        ("manual", "Manual"),
        ("import", "Import"),
        ("mqtt_live", "MQTT Live"),
    ]

    organization = models.ForeignKey("core.Organization", on_delete=models.CASCADE, related_name="assets")
    device_group = models.ForeignKey(DeviceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name="assets")
    name = models.CharField(max_length=180)
    asset_id = models.CharField(max_length=80, unique=True)
    asset_type = models.CharField(max_length=24, choices=ASSET_TYPE_CHOICES, db_index=True)
    vendor = models.CharField(max_length=120, blank=True)
    model = models.CharField(max_length=120, blank=True)
    firmware = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    mac_address = models.CharField(max_length=24, blank=True)
    location = models.CharField(max_length=180, blank=True)
    zone = models.CharField(max_length=120, blank=True, db_index=True)
    protocol = models.CharField(max_length=24, choices=PROTOCOL_CHOICES, default="modbus")
    health_status = models.CharField(max_length=16, choices=HEALTH_CHOICES, default="unknown", db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    is_simulated = models.BooleanField(default=True)
    data_source = models.CharField(max_length=24, choices=SOURCE_CHOICES, default="simulation", db_index=True)
    last_seen = models.DateTimeField(null=True, blank=True, db_index=True)
    position_x = models.FloatField(default=0)
    position_y = models.FloatField(default=0)
    position_z = models.FloatField(default=0)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization", "asset_type"]),
            models.Index(fields=["device_group", "health_status"]),
            models.Index(fields=["zone", "health_status"]),
            models.Index(fields=["is_active", "data_source"]),
        ]


class AssetRelationship(models.Model):
    RELATIONSHIP_CHOICES = [
        ("controls", "Controls"),
        ("depends_on", "Depends On"),
        ("reports_to", "Reports To"),
        ("peers_with", "Peers With"),
        ("linked_to", "Linked To"),
    ]

    source = models.ForeignKey(IndustrialAsset, on_delete=models.CASCADE, related_name="outgoing_relationships")
    target = models.ForeignKey(IndustrialAsset, on_delete=models.CASCADE, related_name="incoming_relationships")
    relationship_type = models.CharField(max_length=24, choices=RELATIONSHIP_CHOICES)
    evidence = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "target", "relationship_type"],
                name="gridshield_asset_relationship_unique",
            )
        ]
