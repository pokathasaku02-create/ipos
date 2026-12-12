# backend/tests/test_officer_account_service.py

"""Unit tests for administrator-created officer accounts."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException

from backend.app.models import Account, AuditLog, Officer, Person
from backend.app.schemas.officer_account import OfficerAccountCreate
from backend.app.services.officer_account_service import (
    create_officer_account,
)


class TestOfficerAccountService(unittest.TestCase):

    def setUp(self):
        self.db = MagicMock()
        self.added_objects = []

        self.officer_role = SimpleNamespace(role_id=3)
        self.station = SimpleNamespace(station_id=8)

        self.request = SimpleNamespace(
            client=SimpleNamespace(host="127.0.0.1")
        )

        self.officer_data = OfficerAccountCreate(
            first_name="Test",
            last_name="Officer",
            email="officer-test@invalid.example",
            station_id=8,
            service_number="TEST-001",
            officer_rank="CONSTABLE",
        )

        self.db.add.side_effect = self.added_objects.append
        self.db.flush.side_effect = self.assign_ids

    def assign_ids(self):
        """Simulate database-generated identifiers during flush."""

        for obj in self.added_objects:
            if isinstance(obj, Person) and obj.person_id is None:
                obj.person_id = 101

            elif isinstance(obj, Account) and obj.account_id is None:
                obj.account_id = 202

            elif isinstance(obj, Officer) and obj.officer_id is None:
                obj.officer_id = 303
                if not obj.duty_status:
                    obj.duty_status = "ON_DUTY"

    def set_query_results(
        self,
        role=None,
        station=None,
        existing_email=None,
        existing_service_number=None,
    ):
        role_result = MagicMock()
        role_result.scalar_one_or_none.return_value = role

        station_result = MagicMock()
        station_result.scalar_one_or_none.return_value = station

        email_result = MagicMock()
        email_result.first.return_value = existing_email

        service_result = MagicMock()
        service_result.first.return_value = existing_service_number

        results = [role_result]

        if station is not None:
            results.append(station_result)
        else:
            results.append(station_result)

        results.append(email_result)
        results.append(service_result)

        self.db.execute.side_effect = results

    def call_service(self):
        return create_officer_account(
            db=self.db,
            officer_data=self.officer_data,
            created_by_account_id=10,
            request=self.request,
        )

    def test_successful_creation_enforces_temporary_password(self):
        self.set_query_results(
            role=self.officer_role,
            station=self.station,
        )

        initial_password = "generated-temporary-password"
        stored_hash = "argon2-hash-value"

        with (
            patch(
                "backend.app.services.officer_account_service.secrets.token_urlsafe",
                return_value=initial_password,
            ) as generate_password,
            patch(
                "backend.app.services.officer_account_service.hash_password",
                return_value=stored_hash,
            ) as hash_password,
        ):
            response = self.call_service()

        generate_password.assert_called_once_with(32)
        hash_password.assert_called_once_with(initial_password)

        account = next(
            obj for obj in self.added_objects
            if isinstance(obj, Account)
        )
        person = next(
            obj for obj in self.added_objects
            if isinstance(obj, Person)
        )
        officer = next(
            obj for obj in self.added_objects
            if isinstance(obj, Officer)
        )
        audit = next(
            obj for obj in self.added_objects
            if isinstance(obj, AuditLog)
        )

        self.assertEqual(account.password_hash, stored_hash)
        self.assertTrue(account.must_change_password)
        self.assertTrue(account.is_active)
        self.assertEqual(account.role_id, 3)

        self.assertEqual(person.person_id, 101)
        self.assertEqual(account.account_id, 202)
        self.assertEqual(officer.officer_id, 303)

        self.assertEqual(audit.actor_id, 10)
        self.assertEqual(audit.action, "OFFICER_ACCOUNT_CREATED")
        self.assertEqual(audit.entity_type, "ACCOUNT")
        self.assertEqual(audit.entity_id, "202")
        self.assertEqual(audit.ip_address, "127.0.0.1")
        self.assertEqual(
            audit.details,
            {
                "person_id": 101,
                "officer_id": 303,
                "station_id": 8,
                "service_number": "TEST-001",
                "role": "OFFICER",
            },
        )

        self.assertNotIn(initial_password, str(audit.details))
        self.assertNotIn(stored_hash, str(audit.details))

        self.assertEqual(response["initial_password"], initial_password)
        self.assertEqual(response["account_id"], 202)
        self.assertEqual(response["person_id"], 101)
        self.assertEqual(response["officer_id"], 303)

        self.db.commit.assert_called_once()
        self.db.rollback.assert_not_called()

    def test_missing_officer_role_is_rejected(self):
        self.set_query_results(role=None)

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 500)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()

    def test_missing_station_is_rejected(self):
        self.set_query_results(
            role=self.officer_role,
            station=None,
        )

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 404)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()

    def test_duplicate_email_is_rejected(self):
        self.set_query_results(
            role=self.officer_role,
            station=self.station,
            existing_email=(202,),
        )

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 409)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()

    def test_duplicate_service_number_is_rejected(self):
        self.set_query_results(
            role=self.officer_role,
            station=self.station,
            existing_service_number=(303,),
        )

        with self.assertRaises(HTTPException) as context:
            self.call_service()

        self.assertEqual(context.exception.status_code, 409)
        self.db.rollback.assert_called_once()
        self.db.commit.assert_not_called()
        self.db.add.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
