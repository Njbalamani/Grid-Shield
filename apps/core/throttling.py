from rest_framework.settings import api_settings
from rest_framework.throttling import SimpleRateThrottle


class DynamicRateThrottle(SimpleRateThrottle):
    def get_rate(self):
        self.THROTTLE_RATES = api_settings.DEFAULT_THROTTLE_RATES
        return super().get_rate()


class TokenBurstThrottle(DynamicRateThrottle):
    scope = "token"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class AnalysisThrottle(DynamicRateThrottle):
    scope = "analysis"

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            ident = f"user:{user.pk}:{ident}"
        return self.cache_format % {"scope": self.scope, "ident": ident}
