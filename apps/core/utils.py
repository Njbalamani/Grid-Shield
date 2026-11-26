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

    query_params = getattr(request, "query_params", None) or getattr(request, "GET", {})
    organization_id = query_params.get("organization") or getattr(request, "data", {}).get("organization")
    if organization_id:
        return Organization.objects.filter(pk=organization_id).first()
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "organization_id", None):
        return user.organization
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
