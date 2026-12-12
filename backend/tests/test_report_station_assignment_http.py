"""
HTTP authorization tests for supervisor station assignment.

Uses the actual reports router, but mocks the service and database
dependency so no MySQL records are created or modified.
"""

import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.reports import router
from backend.app.core.dependencies import AuthenticatedUser, get_current_user
from backend.app.db.dependencies import get_db


class TestReportStationAssignmentHTTP(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)

        # The service is mocked, so this dependency must not open MySQL.
        self.app.dependency_overrides[get_db] = lambda: object()

        self.client = TestClient(self.app)

        self.assignment_result = SimpleNamespace(
            report_station_assignment_id=501,
            report_id=1001,
            station_id=1,
            assigned_by_account_id=3,
            assigned_at=datetime(2026, 12, 9, 10, 0, 0),
            ended_by_account_id=None,
            ended_at=None,
            assignment_reason="Initial station assignment for testing",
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

    @patch("backend.app.api.reports.assign_report_to_station")
    def test_only_supervisor_can_assign_report_to_station(self, service):
        service.return_value = self.assignment_result

        payload = {
            "station_id": 1,
            "assignment_reason": "Initial station assignment for testing",
        }

        expected_statuses = {
            "CITIZEN": 403,
            "OFFICER": 403,
            "SUPERVISOR": 201,
            "ADMINISTRATOR": 403,
        }

        for role_name, expected_status in expected_statuses.items():
            with self.subTest(role=role_name):
                self.set_test_user(role_name)

                response = self.client.post(
                    "/reports/1001/station-assignment",
                    json=payload,
                )

                self.assertEqual(response.status_code, expected_status)

                if role_name == "SUPERVISOR":
                    self.assertEqual(
                        response.json()["report_station_assignment_id"],
                        501,
                    )
                    self.assertEqual(
                        response.json()["assigned_by_account_id"],
                        3,
                    )
                else:
                    self.assertEqual(response.status_code, 403)

        # Only the supervisor request may reach the service.
        self.assertEqual(service.call_count, 1)

    @patch("backend.app.api.reports.assign_report_to_station")
    def test_unauthenticated_request_is_rejected(self, service):
        response = self.client.post(
            "/reports/1001/station-assignment",
            json={
                "station_id": 1,
                "assignment_reason": "Unauthenticated test",
            },
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers.get("www-authenticate"), "Bearer")
        service.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
