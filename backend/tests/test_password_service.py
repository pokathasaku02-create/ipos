# backend/tests/test_password_service.py

"""Unit tests for IPOS password management."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from backend.app.models.audit_log import AuditLog
from backend.app.services.password_service import change_password


class TestPasswordService(unittest.TestCase):

    def setUp(self):
        self.account = SimpleNamespace(
            account_id=42,
            is_active=True,
            password_hash="old-argon2-hash",
            must_change_password=True,
            failed_attempts=3,
            locked_until="locked-state",
        )

        self.db = MagicMock()
        result = MagicMock()
        result.scalar_one_or_none.return_value = self.account
        self.db.execute.return_value = result

        self.request = SimpleNamespace(
            client=SimpleNamespace(host="127.0.0.1")
        )

    def call_service(self):
        return change_password(
            db=self.db,
            account_id=42,
            current_password="Temporary-Password",
            new_password="New-Unique-Password-2026",
            request=self.request,
        )

    def test_mandatory_password_change_records_true(self):
        with (
            patch(
                "backend.app.services.password_service.verify_password",
                side_effect=[True, False],
            ),
            patch(
                "backend.app.services.password_service.hash_password",
                return_value="new-argon2-hash",
            ),
        ):
            response = self.call_service()

        self.assertFalse(self.account.must_change_password)
        self.assertEqual(self.account.password_hash, "new-argon2-hash")
        self.assertEqual(self.account.failed_attempts, 0)
        self.assertIsNone(self.account.locked_until)

        audit = self.db.add.call_args.args[0]
        self.assertIsInstance(audit, AuditLog)
        self.assertEqual(audit.action, "PASSWORD_CHANGED")
        self.assertEqual(audit.actor_id, 42)
        self.assertEqual(audit.entity_id, "42")
        self.assertEqual(audit.ip_address, "127.0.0.1")
        self.assertEqual(
            audit.details,
            {"mandatory_change_completed": True},
        )

        self.assertEqual(
            response["must_change_password"],
            False,
        )
        self.db.commit.assert_called_once()
        self.db.rollback.assert_not_called()

    def test_voluntary_password_change_records_false(self):
        self.account.must_change_password = False

        with (
            patch(
                "backend.app.services.password_service.verify_password",
                side_effect=[True, False],
            ),
            patch(
                "backend.app.services.password_service.hash_password",
                return_value="new-argon2-hash",
            ),
        ):
            self.call_service()

        audit = self.db.add.call_args.args[0]

        self.assertEqual(
            audit.details,
            {"mandatory_change_completed": False},
        )
        self.db.commit.assert_called_once()

    def test_incorrect_current_password_is_rejected(self):
        with patch(
            "backend.app.services.password_service.verify_password",
            return_value=False,
        ):
            with self.assertRaises(HTTPException) as context:
                self.call_service()

        self.assertEqual(context.exception.status_code, 400)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()

    def test_reusing_current_password_is_rejected(self):
        with patch(
            "backend.app.services.password_service.verify_password",
            side_effect=[True, True],
        ):
            with self.assertRaises(HTTPException) as context:
                self.call_service()

        self.assertEqual(context.exception.status_code, 400)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()

    def test_inactive_account_is_rejected(self):
        self.account.is_active = False

        with patch(
            "backend.app.services.password_service.verify_password"
        ) as verify:
            with self.assertRaises(HTTPException) as context:
                self.call_service()

        self.assertEqual(context.exception.status_code, 401)
        verify.assert_not_called()
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()

    def test_missing_account_is_rejected(self):
        self.db.execute.return_value.scalar_one_or_none.return_value = None

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 401)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()

    def test_database_failure_rolls_back(self):
        self.db.execute.side_effect = SQLAlchemyError(
            "simulated database failure"
        )

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 500)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
