from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

SENSITIVE_TOKENS = ("password", "token", "secret", "credential", "authorization", "api_key", "private_key")


def sanitize(value):
    if isinstance(value, dict):
        return {key: ("***REDACTED***" if any(token in str(key).lower() for token in SENSITIVE_TOKENS) else sanitize(item)) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    if isinstance(value, str) and any(token in value.lower() for token in SENSITIVE_TOKENS):
        return "***REDACTED***"
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, (UUID, Decimal)):
        return str(value)
    return value


def safe_float(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def request_organization(request):
    from apps.core.models import Organization
    from apps.core.permissions import has_role

    query_params = getattr(request, "query_params", None) or getattr(request, "GET", {})
    organization_id = query_params.get("organization") or getattr(request, "data", {}).get("organization")
    user = getattr(request, "user", None)
    is_authenticated = user is not None and getattr(user, "is_authenticated", False)
    is_admin = is_authenticated and has_role(user, {"admin"})

    if is_authenticated and getattr(user, "organization_id", None):
        if organization_id and str(organization_id) != str(user.organization_id) and not is_admin:
            return user.organization
        if organization_id:
            return Organization.objects.filter(pk=organization_id).first()
        return user.organization
    if is_authenticated and is_admin:
        if organization_id:
            return Organization.objects.filter(pk=organization_id).first()
        return Organization.objects.first()
    if is_authenticated:
        return None
    return Organization.objects.first()


def topic_matches(topic, pattern):
    regex_parts = []
    for part in pattern.split("/"):
        if part == "#":
            regex_parts.append(".*")
        elif part == "+":
            regex_parts.append("[^/]+")
        else:
            regex_parts.append(part.replace(".", "\\."))
    import re

    return bool(re.fullmatch("/".join(regex_parts), topic))
