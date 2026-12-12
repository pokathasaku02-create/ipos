# backend/tests/test_auth_password_http.py

"""HTTP tests for authentication and mandatory password-change routes."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.auth import router as auth_router
from backend.app.core.dependencies import (
    get_current_user_for_password_change,
)
from backend.app.db.dependencies import get_db


class TestAuthPasswordHTTP(unittest.TestCase):

    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(auth_router)

        self.db = MagicMock()

        self.user = SimpleNamespace(
            account_id=42,
            person_id=17,
            email="officer@test.com",
            role_name="OFFICER",
            must_change_password=True,
        )

        self.app.dependency_overrides[get_db] = lambda: self.db

        self.app.dependency_overrides[
            get_current_user_for_password_change
        ] = lambda: self.user

        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.client.close()

    @patch(
        "backend.app.api.auth.authenticate_user",
        return_value=("test-access-token", True),
    )
    def test_login_returns_mandatory_password_change_status(
        self,
        mock_authenticate,
    ):
        response = self.client.post(
            "/auth/login",
            json={
                "email": "officer@test.com",
                "password": "Temporary-Password",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "access_token": "test-access-token",
                "token_type": "bearer",
                "must_change_password": True,
            },
        )

        mock_authenticate.assert_called_once()

    def test_current_user_route_allows_pending_account(self):
        response = self.client.get("/auth/me")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "account_id": 42,
                "person_id": 17,
                "email": "officer@test.com",
                "role": "OFFICER",
            },
        )

    @patch(
        "backend.app.api.auth.change_password",
        return_value={
            "message": "Password changed successfully.",
            "must_change_password": False,
        },
    )
    def test_change_password_route_uses_authenticated_account(
        self,
        mock_change_password,
    ):
        response = self.client.post(
            "/auth/change-password",
            json={
                "current_password": "Temporary-Password",
                "new_password": "New-Unique-Password-2026",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["must_change_password"],
            False,
        )

        mock_change_password.assert_called_once()

        call_arguments = mock_change_password.call_args.kwargs

        self.assertEqual(call_arguments["db"], self.db)
        self.assertEqual(call_arguments["account_id"], 42)
        self.assertEqual(
            call_arguments["current_password"],
            "Temporary-Password",
        )
        self.assertEqual(
            call_arguments["new_password"],
            "New-Unique-Password-2026",
        )
        self.assertIsNotNone(call_arguments["request"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
