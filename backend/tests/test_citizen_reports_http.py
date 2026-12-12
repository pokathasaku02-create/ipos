"""HTTP authorization tests for citizen report endpoints."""

import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.reports import router
from backend.app.core.dependencies import AuthenticatedUser, get_current_user
from backend.app.db.dependencies import get_db


class TestCitizenReportsHTTP(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[get_db] = lambda: object()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def authenticate_as(self, role, account_id=25):
        user = AuthenticatedUser(
            account_id=account_id,
            person_id=account_id,
            email=f"{role.lower()}@ipos.invalid",
            role_name=role,
        )
        self.app.dependency_overrides[get_current_user] = lambda: user

    @staticmethod
    def fake_report():
        now = datetime(2026, 12, 10, 10, 0, 0)

        return SimpleNamespace(
            report_id=501,
            report_reference="IPOS-CITIZEN-TEST-501",
            source_type="CITIZEN",
            submitted_by_account_id=25,
            report_title="Test citizen report",
            description="Synthetic report for HTTP testing.",
            incident_datetime=None,
            incident_location="Maseru",
            station_id=None,
            status="PENDING_TRIAGE",
            rejection_reason=None,
            created_at=now,
            updated_at=now,
        )

    def test_only_citizens_can_submit_citizen_reports(self):
        payload = {
            "report_title": "Test citizen report",
            "description": "Synthetic report for HTTP testing.",
            "incident_location": "Maseru",
        }

        expected = {
            "CITIZEN": 201,
            "OFFICER": 201,
            "SUPERVISOR": 403,
            "ADMINISTRATOR": 403,
        }

        with patch(
            "backend.app.api.reports.submit_citizen_report"
        ) as service:
            service.return_value = self.fake_report()

            for role, expected_status in expected.items():
                with self.subTest(role=role):
                    self.authenticate_as(role)

                    response = self.client.post(
                        "/reports/citizen",
                        json=payload,
                    )

                    self.assertEqual(
                        response.status_code,
                        expected_status,
                    )

            self.assertEqual(service.call_count, 2)

            kwargs = service.call_args.kwargs
            self.assertEqual(kwargs["submitted_by_account_id"], 25)
            self.assertEqual(kwargs["report_data"].report_title,
                             "Test citizen report")

    def test_client_cannot_choose_submitter_account(self):
        self.authenticate_as("CITIZEN", account_id=25)

        payload = {
            "report_title": "Test citizen report",
            "description": "Synthetic report for HTTP testing.",
            "submitted_by_account_id": 999,
            "incident_location": "Maseru",
        }

        with patch(
            "backend.app.api.reports.submit_citizen_report"
        ) as service:
            service.return_value = self.fake_report()

            response = self.client.post(
                "/reports/citizen",
                json=payload,
            )

            self.assertEqual(response.status_code, 422)
            service.assert_not_called()

    def test_only_citizens_can_view_own_reports(self):
        expected = {
            "CITIZEN": 200,
            "OFFICER": 403,
            "SUPERVISOR": 403,
            "ADMINISTRATOR": 403,
        }

        with patch(
            "backend.app.api.reports.list_own_citizen_reports"
        ) as service:
            service.return_value = [self.fake_report()]

            for role, expected_status in expected.items():
                with self.subTest(role=role):
                    self.authenticate_as(role)

                    response = self.client.get("/reports/mine")

                    self.assertEqual(
                        response.status_code,
                        expected_status,
                    )

            self.assertEqual(service.call_count, 1)
            self.assertEqual(
                service.call_args.kwargs["citizen_account_id"],
                25,
            )

    def test_unauthenticated_requests_are_rejected(self):
        payload = {
            "report_title": "Test citizen report",
            "description": "Synthetic report for HTTP testing.",
        }

        response = self.client.post(
            "/reports/citizen",
            json=payload,
        )
        self.assertEqual(response.status_code, 401)

        response = self.client.get("/reports/mine")
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
