from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.core.models import Organization

User = get_user_model()


class AccountsTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Test Industrial", slug="test-industrial")
        self.admin = User.objects.create_user(username="admin", password="AdminPass123!", role="admin", organization=self.organization)
        self.analyst = User.objects.create_user(username="analyst", password="AnalystPass123!", role="analyst", organization=self.organization)
        self.viewer = User.objects.create_user(username="viewer", password="ViewerPass123!", role="viewer", organization=self.organization)
        self.client = APIClient()

    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_token_endpoint_returns_token_and_role(self):
        response = self.client.post("/api/accounts/token/", {"username": "analyst", "password": "AnalystPass123!"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["role"], "analyst")

    def test_me_endpoint_returns_current_user(self):
        self.authenticate(self.viewer)
        response = self.client.get("/api/accounts/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "viewer")
        self.assertEqual(response.data["role"], "viewer")

    def test_viewer_cannot_create_user(self):
        self.authenticate(self.viewer)
        response = self.client.post(
            "/api/accounts/users/",
            {"username": "newuser", "password": "Pass12345!", "role": "viewer", "organization": self.organization.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_admin_can_create_user(self):
        self.authenticate(self.admin)
        response = self.client.post(
            "/api/accounts/users/",
            {"username": "newuser", "password": "Pass12345!", "role": "analyst", "organization": self.organization.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(User.objects.filter(username="newuser", role="analyst").exists())

    @override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"token": "2/min", "analysis": "10/min"}})
    def test_token_endpoint_throttles_repeated_attempts(self):
        client = APIClient(REMOTE_ADDR="10.20.30.40")
        statuses = [
            client.post("/api/accounts/token/", {"username": "analyst", "password": "AnalystPass123!"}, format="json").status_code
            for _ in range(3)
        ]
        self.assertEqual(statuses, [200, 200, 429])
