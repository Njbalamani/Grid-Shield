from django.apps import apps
from django.db.models.signals import post_delete, post_save

from apps.core.middleware import get_current_ip, get_current_user, is_audit_suspended
from apps.core.models import AuditLog
from apps.core.utils import sanitize

AUDITED_MODELS = [
    ("accounts", "User"),
    ("core", "Organization"),
    ("assets", "IndustrialAsset"),
    ("assets", "DeviceGroup"),
    ("assets", "AssetRelationship"),
    ("scada", "SCADAEvent"),
    ("scada", "SCADAImport"),
    ("mqtt", "MQTTMessage"),
    ("mqtt", "MQTTTopicActivity"),
    ("mqtt", "MQTTSubscription"),
    ("sensors", "SensorReading"),
    ("network", "NetworkEvent"),
    ("ai", "AnomalyFinding"),
    ("ai", "ThreatDetection"),
    ("ai", "ModelPerformance"),
    ("incidents", "SecurityIncident"),
    ("incidents", "IncidentAssignment"),
    ("incidents", "IncidentNote"),
    ("reports", "Report"),
]


def model_details(instance):
    details = {}
    for field in instance._meta.concrete_fields:
        if field.name in {"password", "token", "key", "secret"}:
            continue
        value = getattr(instance, field.name, None)
        if value is None:
            continue
        if hasattr(value, "pk") and not isinstance(value, (str, int, float, bool)):
            value = str(value)
        if isinstance(value, str) and len(value) > 180:
            value = value[:180] + "..."
        details[field.name] = value
    return sanitize(details)


def log_save(sender, instance, created, **kwargs):
    if isinstance(instance, AuditLog) or is_audit_suspended():
        return
    user = get_current_user()
    AuditLog.objects.create(
        user=user,
        action="create" if created else "update",
        content_type_label=f"{instance._meta.app_label}.{instance._meta.model_name}",
        object_id=str(instance.pk),
        details=model_details(instance),
        ip_address=get_current_ip(),
    )


def log_delete(sender, instance, **kwargs):
    if isinstance(instance, AuditLog) or is_audit_suspended():
        return
    user = get_current_user()
    AuditLog.objects.create(
        user=user,
        action="delete",
        content_type_label=f"{instance._meta.app_label}.{instance._meta.model_name}",
        object_id=str(instance.pk),
        details=model_details(instance),
        ip_address=get_current_ip(),
    )


def register_audit_signals():
    for app_label, model_name in AUDITED_MODELS:
        model = apps.get_model(app_label, model_name)
        uid = f"gridshield_audit_{app_label}_{model_name}"
        post_save.connect(log_save, sender=model, weak=False, dispatch_uid=f"{uid}_save")
        post_delete.connect(log_delete, sender=model, weak=False, dispatch_uid=f"{uid}_delete")
