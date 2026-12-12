"""HTTP authorization tests for officer operational report viewing."""

import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core.dependencies import AuthenticatedUser, get_current_user
from backend.app.db.dependencies import get_db
from backend.app.main import app


def fake_report():
    return SimpleNamespace(
        report_id=101,
        report_reference="IPOS-VIEW-TEST-101",
        source_type="OFFICER",
        submitted_by_account_id=1,
        report_title="HTTP report viewing test",
        description="Synthetic report used for HTTP authorization tests.",
        incident_datetime=None,
        incident_location=None,
        station_id=1,
        status="ASSIGNED",
        rejection_reason=None,
        created_at=datetime(2026, 1, 1),
        updated_at=datetime(2026, 1, 1),
    )


class TestReportViewHTTP(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = lambda: object()

    def tearDown(self):
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_db, None)

    def authenticate_as(self, role):
        user = AuthenticatedUser(
            account_id=1,
            person_id=1,
            email="test.user@ipos.invalid",
            role_name=role,
        )
        app.dependency_overrides[get_current_user] = lambda: user

    def test_only_officers_can_list_reports(self):
        for role in ("CITIZEN", "SUPERVISOR", "ADMINISTRATOR"):
            with self.subTest(role=role):
                self.authenticate_as(role)
                response = self.client.get("/reports")
                self.assertEqual(response.status_code, 403)

    def test_only_officers_can_view_report_details(self):
        for role in ("CITIZEN", "SUPERVISOR", "ADMINISTRATOR"):
            with self.subTest(role=role):
                self.authenticate_as(role)
                response = self.client.get("/reports/101")
                self.assertEqual(response.status_code, 403)

    def test_unauthenticated_list_is_rejected(self):
        response = self.client.get("/reports")
        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_detail_is_rejected(self):
        response = self.client.get("/reports/101")
        self.assertEqual(response.status_code, 401)

    @patch("backend.app.api.reports.list_accessible_reports")
    def test_officer_can_list_accessible_reports(self, service):
        self.authenticate_as("OFFICER")
        service.return_value = [fake_report()]

        response = self.client.get("/reports")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["report_id"], 101)
        service.assert_called_once()
        self.assertEqual(service.call_args.kwargs["officer_account_id"], 1)

    @patch("backend.app.api.reports.get_accessible_report")
    def test_officer_can_view_accessible_report(self, service):
        self.authenticate_as("OFFICER")
        service.return_value = fake_report()

        response = self.client.get("/reports/101")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["report_id"], 101)
        service.assert_called_once()
        self.assertEqual(service.call_args.kwargs["report_id"], 101)
        self.assertEqual(service.call_args.kwargs["officer_account_id"], 1)


if __name__ == "__main__":
    unittest.main()
