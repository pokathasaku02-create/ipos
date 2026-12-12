# backend/tests/test_officer_account_http.py

"""HTTP authorization tests for administrator officer-account creation."""

import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.admin import router as admin_router
from backend.app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
)
from backend.app.db.dependencies import get_db


class TestOfficerAccountHTTP(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(admin_router)

        self.app.dependency_overrides[get_db] = lambda: None

        self.client = TestClient(self.app)

        self.payload = {
            "first_name": "Test",
            "last_name": "Officer",
            "email": "officer-test@invalid.example",
            "station_id": 8,
            "service_number": "TEST-001",
            "officer_rank": "CONSTABLE",
        }

        self.successful_result = {
            "account_id": 202,
            "person_id": 101,
            "officer_id": 303,
            "first_name": "Test",
            "last_name": "Officer",
            "email": "officer-test@invalid.example",
            "station_id": 8,
            "service_number": "TEST-001",
            "officer_rank": "CONSTABLE",
            "specialisation": "GENERAL",
            "duty_status": "ON_DUTY",
            "initial_password": "generated-temporary-password",
        }

    def set_test_user(self, role_name):
        user = AuthenticatedUser(
            account_id=10,
            person_id=20,
            email="administrator-test@invalid.example",
            role_name=role_name,
        )

        self.app.dependency_overrides[get_current_user] = (
            lambda: user
        )

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    def test_only_administrator_can_create_officer_accounts(self):
        expected_statuses = {
            "CITIZEN": 403,
            "OFFICER": 403,
            "SUPERVISOR": 403,
            "ADMINISTRATOR": 201,
        }

        with patch(
            "backend.app.api.admin.create_officer_account",
            return_value=self.successful_result,
        ) as mock_create:

            for role_name, expected_status in expected_statuses.items():
                with self.subTest(role=role_name):
                    self.set_test_user(role_name)

                    response = self.client.post(
                        "/admin/officers",
                        json=self.payload,
                    )

                    self.assertEqual(
                        response.status_code,
                        expected_status,
                    )

            self.assertEqual(mock_create.call_count, 1)

            call_arguments = mock_create.call_args.kwargs

            self.assertEqual(
                call_arguments["created_by_account_id"],
                10,
            )

    def test_administrator_receives_created_account_response(self):
        self.set_test_user("ADMINISTRATOR")

        with patch(
            "backend.app.api.admin.create_officer_account",
            return_value=self.successful_result,
        ) as mock_create:

            response = self.client.post(
                "/admin/officers",
                json=self.payload,
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["account_id"], 202)
        self.assertEqual(response.json()["officer_id"], 303)
        self.assertEqual(
            response.json()["initial_password"],
            "generated-temporary-password",
        )

        mock_create.assert_called_once()

    def test_client_cannot_supply_privileged_account_fields(self):
        self.set_test_user("ADMINISTRATOR")

        forbidden_fields = {
            "role": "ADMINISTRATOR",
            "password": "ClientSuppliedPassword123",
            "is_active": False,
            "must_change_password": False,
            "account_id": 999,
        }

        with patch(
            "backend.app.api.admin.create_officer_account"
        ) as mock_create:

            for field, value in forbidden_fields.items():
                with self.subTest(field=field):
                    payload = {
                        **self.payload,
                        field: value,
                    }

                    response = self.client.post(
                        "/admin/officers",
                        json=payload,
                    )

                    self.assertEqual(response.status_code, 422)

            mock_create.assert_not_called()

    def test_unauthenticated_request_is_rejected(self):
        response = self.client.post(
            "/admin/officers",
            json=self.payload,
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)
