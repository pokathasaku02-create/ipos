"""
IPOS HTTP Authorization Integration Tests

Purpose:
    Verify that FastAPI enforces role and permission restrictions
    when HTTP requests reach protected endpoints.

Security coverage:
    1. Evidence registration is restricted to permitted roles.
    2. Broad person searches are restricted to administrators.
    3. Multiple required permissions use ALL-of enforcement.
    4. Unauthenticated requests are rejected.

Test isolation:
    - Uses a separate FastAPI application.
    - Does not register routes on the production IPOS application.
    - Uses dependency overrides to supply test identities.
    - Does not insert, update or delete MySQL records.
"""

import unittest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend.app.core.authorization import require_permissions
from backend.app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
)
from backend.app.core.permissions import Permission


class TestHTTPAuthorization(unittest.TestCase):
    """HTTP-level tests for IPOS role and permission enforcement."""

    def setUp(self):
        """
        Create an isolated FastAPI application for each test.

        A fresh application prevents test endpoints and dependency
        overrides from affecting the production IPOS application.
        """

        self.app = FastAPI()

        # -----------------------------------------------------
        # Temporary test endpoint: evidence registration.
        # -----------------------------------------------------
        #
        # Only roles possessing REGISTER_EVIDENCE may access it.
        @self.app.get(
            "/test/evidence",
            dependencies=[
                Depends(
                    require_permissions(
                        Permission.REGISTER_EVIDENCE
                    )
                )
            ],
        )
        def evidence_endpoint():
            return {"message": "Evidence access granted."}

        # -----------------------------------------------------
        # Temporary test endpoint: broad person search.
        # -----------------------------------------------------
        #
        # Only roles possessing SEARCH_ALL_PERSON_RECORDS may
        # access this endpoint.
        @self.app.get(
            "/test/person-search",
            dependencies=[
                Depends(
                    require_permissions(
                        Permission.SEARCH_ALL_PERSON_RECORDS
                    )
                )
            ],
        )
        def person_search_endpoint():
            return {"message": "Person search access granted."}

        # -----------------------------------------------------
        # Temporary test endpoint: multiple permissions.
        # -----------------------------------------------------
        #
        # A user must possess BOTH permissions to access it.
        @self.app.get(
            "/test/all-of",
            dependencies=[
                Depends(
                    require_permissions(
                        Permission.REGISTER_EVIDENCE,
                        Permission.CREATE_CASE_FROM_APPROVED_REQUEST,
                    )
                )
            ],
        )
        def all_of_endpoint():
            return {"message": "Both permissions granted."}

        # Create a test HTTP client for the isolated application.
        self.client = TestClient(self.app)

    def set_test_user(self, role_name):
        """
        Supply a test identity through FastAPI dependency overrides.

        This bypasses database authentication for authorization
        tests while still executing the real authorization logic.
        """

        test_user = AuthenticatedUser(
            account_id=100,
            person_id=100,
            email="authorization-test@invalid.example",
            role_name=role_name,
        )

        # Replace get_current_user only inside this test application.
        self.app.dependency_overrides[get_current_user] = (
            lambda: test_user
        )

    def tearDown(self):
        """
        Remove dependency overrides and close the test client.

        This prevents test identities from leaking into other tests.
        """

        self.app.dependency_overrides.clear()
        self.client.close()

    def test_evidence_registration_for_all_four_roles(self):
        """Only officers and supervisors may register evidence."""

        expected_statuses = {
            "CITIZEN": 403,
            "OFFICER": 200,
            "SUPERVISOR": 200,
            "ADMINISTRATOR": 403,
        }

        for role_name, expected_status in expected_statuses.items():
            with self.subTest(role=role_name):

                self.set_test_user(role_name)

                response = self.client.get("/test/evidence")

                self.assertEqual(
                    response.status_code,
                    expected_status,
                )

    def test_broad_person_search_for_all_four_roles(self):
        """Only administrators may perform broad person searches."""

        expected_statuses = {
            "CITIZEN": 403,
            "OFFICER": 403,
            "SUPERVISOR": 403,
            "ADMINISTRATOR": 200,
        }

        for role_name, expected_status in expected_statuses.items():
            with self.subTest(role=role_name):

                self.set_test_user(role_name)

                response = self.client.get("/test/person-search")

                self.assertEqual(
                    response.status_code,
                    expected_status,
                )

    def test_all_of_rejects_user_with_only_one_permission(self):
        """
        An officer has REGISTER_EVIDENCE but lacks
        CREATE_CASE_FROM_APPROVED_REQUEST.

        The endpoint must reject the request.
        """

        self.set_test_user("OFFICER")

        response = self.client.get("/test/all-of")

        self.assertEqual(response.status_code, 403)

    def test_all_of_accepts_user_with_both_permissions(self):
        """A supervisor possesses both required permissions."""

        self.set_test_user("SUPERVISOR")

        response = self.client.get("/test/all-of")

        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_request_is_rejected(self):
        """
        A request without bearer credentials must receive HTTP 401.

        get_current_user rejects missing credentials before querying
        MySQL, so this test does not require a database connection.
        """

        response = self.client.get("/test/evidence")

        self.assertEqual(response.status_code, 401)

        self.assertEqual(
            response.headers.get("www-authenticate"),
            "Bearer",
        )


if __name__ == "__main__":
    # Execute the HTTP authorization tests when run directly.
    unittest.main(verbosity=2)
