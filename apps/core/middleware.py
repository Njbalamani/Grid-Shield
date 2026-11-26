from contextlib import contextmanager
from threading import local

_state = local()


@contextmanager
def suspend_audit():
    previous = getattr(_state, "suspend_audit", False)
    _state.suspend_audit = True
    try:
        yield
    finally:
        _state.suspend_audit = previous


def is_audit_suspended():
    return getattr(_state, "suspend_audit", False)


def get_current_user():
    return getattr(_state, "user", None)


def get_current_ip():
    return getattr(_state, "ip", None)


class AuditContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        _state.user = user if user is not None and getattr(user, "is_authenticated", False) else None
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
        _state.ip = x_forwarded_for.split(",")[0].strip() if x_forwarded_for else request.META.get("REMOTE_ADDR")
        try:
            return self.get_response(request)
        finally:
            _state.user = None
            _state.ip = None
