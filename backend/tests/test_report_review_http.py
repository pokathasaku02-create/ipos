"""HTTP authorization tests for supervisor report review."""

import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.reports import router
from backend.app.core.dependencies import AuthenticatedUser, get_current_user
from backend.app.db.dependencies import get_db


class TestReportReviewHTTP(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.app.dependency_overrides[get_db] = lambda: object()
        self.client = TestClient(self.app)

        self.reviewed_report = SimpleNamespace(
            report_id=1001,
            report_reference="IPOS-TEST-REVIEW-001",
            source_type="OFFICER",
            submitted_by_account_id=1,
            report_title="Test report review",
            description="Synthetic report for HTTP authorization testing.",
            incident_datetime=None,
            incident_location=None,
            station_id=None,
            status="UNDER_REVIEW",
            rejection_reason=None,
            created_at=datetime(2026, 12, 9, 10, 0, 0),
            updated_at=datetime(2026, 12, 9, 10, 5, 0),
        )

    def set_test_user(self, role_name):
        user = AuthenticatedUser(
            account_id=3 if role_name == "SUPERVISOR" else 1,
            person_id=3 if role_name == "SUPERVISOR" else 1,
            email=f"{role_name.lower()}@ipos.invalid",
            role_name=role_name,
        )
        self.app.dependency_overrides[get_current_user] = lambda: user

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    @patch("backend.app.api.reports.review_operational_report")
    def test_only_supervisor_can_review_report(self, service):
        service.return_value = self.reviewed_report

        expected_statuses = {
            "CITIZEN": 403,
            "OFFICER": 403,
            "SUPERVISOR": 200,
            "ADMINISTRATOR": 403,
        }

        for role_name, expected_status in expected_statuses.items():
            with self.subTest(role=role_name):
                self.set_test_user(role_name)

                response = self.client.post("/reports/1001/review")

                self.assertEqual(response.status_code, expected_status)

                if role_name == "SUPERVISOR":
                    self.assertEqual(response.json()["status"], "UNDER_REVIEW")
                    self.assertEqual(response.json()["report_id"], 1001)

        self.assertEqual(service.call_count, 1)

        call_kwargs = service.call_args.kwargs
        self.assertEqual(call_kwargs["report_id"], 1001)
        self.assertEqual(call_kwargs["reviewed_by_account_id"], 3)

    @patch("backend.app.api.reports.review_operational_report")
    def test_unauthenticated_request_is_rejected(self, service):
        response = self.client.post("/reports/1001/review")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers.get("www-authenticate"), "Bearer")
        service.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
