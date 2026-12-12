"""HTTP authorization tests for report access management."""

import unittest
from datetime import datetime
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core.authorization import get_current_user
from backend.app.core.dependencies import AuthenticatedUser
from backend.app.db.dependencies import get_db
from backend.app.main import app


class TestReportAccessHTTP(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_db] = lambda: object()

    def tearDown(self):
        app.dependency_overrides.clear()

    def authenticate_as(self, role):
        account_id = 3 if role == "SUPERVISOR" else 1

        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            account_id=account_id,
            person_id=account_id,
            email=f"{role.lower()}@ipos.invalid",
            role_name=role,
        )

    @staticmethod
    def access_record(revoked=False):
        now = datetime.now()

        return type(
            "Access",
            (),
            {
                "report_access_id": 1,
                "report_id": 1001,
                "officer_account_id": 1,
                "granted_by_account_id": 3,
                "granted_at": now,
                "revoked_by_account_id": 3 if revoked else None,
                "revoked_at": now if revoked else None,
            },
        )()

    def test_only_supervisor_can_grant_access(self):
        for role in ("CITIZEN", "OFFICER", "ADMINISTRATOR"):
            with self.subTest(role=role):
                self.authenticate_as(role)

                response = self.client.post(
                    "/reports/1001/access",
                    json={
                        "officer_account_id": 1,
                        "reason": "Test access",
                    },
                )

                self.assertEqual(response.status_code, 403)

        self.authenticate_as("SUPERVISOR")

        with patch(
            "backend.app.api.reports.grant_report_access"
        ) as grant:
            grant.return_value = self.access_record()

            response = self.client.post(
                "/reports/1001/access",
                json={
                    "officer_account_id": 1,
                    "reason": "Test access",
                },
            )

            self.assertEqual(response.status_code, 201)
            grant.assert_called_once()

    def test_only_supervisor_can_revoke_access(self):
        for role in ("CITIZEN", "OFFICER", "ADMINISTRATOR"):
            with self.subTest(role=role):
                self.authenticate_as(role)

                response = self.client.delete(
                    "/reports/1001/access/1"
                )

                self.assertEqual(response.status_code, 403)

        self.authenticate_as("SUPERVISOR")

        with patch(
            "backend.app.api.reports.revoke_report_access"
        ) as revoke:
            revoke.return_value = self.access_record(revoked=True)

            response = self.client.delete(
                "/reports/1001/access/1"
            )

            self.assertEqual(response.status_code, 200)
            revoke.assert_called_once()

    def test_unauthenticated_requests_are_rejected(self):
        response = self.client.post(
            "/reports/1001/access",
            json={
                "officer_account_id": 1,
                "reason": "Test access",
            },
        )
        self.assertEqual(response.status_code, 401)

        response = self.client.delete(
            "/reports/1001/access/1"
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
