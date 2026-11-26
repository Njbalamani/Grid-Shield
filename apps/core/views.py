from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class APIRootView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, format=None):
        return Response(
            {
                "name": "GridShield REST API",
                "version": "1.0",
                "mode": settings.GRIDSHIELD_MODE,
                "endpoints": {
                    "accounts": "/api/accounts/",
                    "assets": "/api/assets/",
                    "scada": "/api/scada/",
                    "mqtt": "/api/mqtt/",
                    "sensors": "/api/sensors/",
                    "network": "/api/network/",
                    "ai": "/api/ai/",
                    "incidents": "/api/incidents/",
                    "reports": "/api/reports/",
                    "health": "/health/",
                },
            }
        )
