from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from apps.core.models import Organization
from apps.reports.models import Report
from apps.reports.services import generate_report

User = get_user_model()


class ReportTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name="Report Org", slug="report-org")
        self.analyst = User.objects.create_user(username="analyst", password="Pass12345!", role="analyst", organization=self.organization)

    def test_json_report_generation(self):
        report = generate_report(self.organization, "Overview", "overview", "json", self.analyst)
        self.assertEqual(report.status, "ready")
        self.assertIn('"organization"', report.content)
        self.assertEqual(Report.objects.count(), 1)

    def test_csv_report_generation(self):
        report = generate_report(self.organization, "Inventory", "inventory", "csv", self.analyst)
        self.assertIn("section", report.content)
        self.assertEqual(report.format, "csv")

    def test_download_endpoint_returns_attachment(self):
        report = generate_report(self.organization, "Overview", "overview", "json", self.analyst)
        token, _ = Token.objects.get_or_create(user=self.analyst)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = client.get(f"/api/reports/reports/{report.pk}/download/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
