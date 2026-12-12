# backend/tests/test_password_authentication.py

"""Tests for mandatory password-change authentication restrictions."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.core.dependencies import (
    get_current_user,
    get_current_user_for_password_change,
)


class TestPasswordAuthentication(unittest.TestCase):

    def setUp(self):
        self.account = SimpleNamespace(
            account_id=42,
            person_id=17,
            email="officer@test.com",
            is_active=True,
            must_change_password=True,
            role_id=2,
        )

        self.db = MagicMock()
        result = MagicMock()
        result.one_or_none.return_value = (self.account, "OFFICER")
        self.db.execute.return_value = result

        self.credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="test-token",
        )

        self.token_patch = patch(
            "backend.app.core.dependencies.decode_access_token",
            return_value={"sub": "42"},
        )
        self.token_patch.start()
        self.addCleanup(self.token_patch.stop)

    def test_pending_account_is_blocked_from_normal_access(self):
        with self.assertRaises(HTTPException) as context:
            get_current_user(
                credentials=self.credentials,
                db=self.db,
            )

        self.assertEqual(context.exception.status_code, 403)
        self.assertEqual(
            context.exception.detail,
            "Password change required before accessing this resource.",
        )

    def test_pending_account_can_authenticate_for_password_change(self):
        user = get_current_user_for_password_change(
            credentials=self.credentials,
            db=self.db,
        )

        self.assertEqual(user.account_id, 42)
        self.assertEqual(user.person_id, 17)
        self.assertEqual(user.role_name, "OFFICER")
        self.assertTrue(user.must_change_password)

    def test_account_without_pending_change_gets_normal_access(self):
        self.account.must_change_password = False

        user = get_current_user(
            credentials=self.credentials,
            db=self.db,
        )

        self.assertEqual(user.account_id, 42)
        self.assertEqual(user.role_name, "OFFICER")
        self.assertFalse(user.must_change_password)

    def test_inactive_account_is_rejected_from_normal_access(self):
        self.account.is_active = False
        self.account.must_change_password = False

        with self.assertRaises(HTTPException) as context:
            get_current_user(
                credentials=self.credentials,
                db=self.db,
            )

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(context.exception.detail, "Account is inactive.")

    def test_inactive_account_is_rejected_for_password_change(self):
        self.account.is_active = False

        with self.assertRaises(HTTPException) as context:
            get_current_user_for_password_change(
                credentials=self.credentials,
                db=self.db,
            )

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(context.exception.detail, "Account is inactive.")

    def test_missing_credentials_are_rejected(self):
        with self.assertRaises(HTTPException) as context:
            get_current_user(
                credentials=None,
                db=self.db,
            )

        self.assertEqual(context.exception.status_code, 401)
        self.db.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
