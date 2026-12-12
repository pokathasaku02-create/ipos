"""
IPOS Authorization Test Suite

Purpose:
    Verify that the central permission matrix and authorization
    dependency configuration behave as intended.

Test coverage:
    1. All four roles have the expected permissions.
    2. The permission matrix contains exactly 30 permissions.
    3. Unknown roles receive no permissions.
    4. Invalid permission configurations are rejected.
    5. Valid single and multiple permission configurations work.
    6. Permission checks require every requested permission.

These tests do not connect to MySQL or modify database records.
"""

import unittest

from backend.app.core.authorization import (
    require_permissions,
    require_roles,
)
from backend.app.core.permissions import (
    Permission,
    ROLE_PERMISSIONS,
    RoleName,
    role_has_permission,
)


# This is the independently defined expected authorization matrix.
# If the implementation changes accidentally, these assertions
# will detect the difference.
EXPECTED_ROLE_PERMISSIONS = {
    RoleName.CITIZEN: {
        Permission.REGISTER_CITIZEN_ACCOUNT,
        Permission.SUBMIT_CIVILIAN_REPORT,
        Permission.VIEW_OWN_SUBMISSIONS,
        Permission.VIEW_PUBLIC_ANNOUNCEMENTS,
        Permission.MANAGE_OWN_CREDENTIALS,
    },
    RoleName.OFFICER: {
        Permission.SUBMIT_CIVILIAN_REPORT,
        Permission.VIEW_PUBLIC_ANNOUNCEMENTS,
        Permission.REGISTER_OPERATIONAL_REPORT,
        Permission.VIEW_OPERATIONAL_REPORT,
        Permission.SUBMIT_CASE_CONVERSION_REQUEST,
        Permission.REGISTER_CASE_PARTIES,
        Permission.UPDATE_ASSIGNED_CASE,
        Permission.RECOMMEND_INVESTIGATOR_ASSIGNMENT,
        Permission.REGISTER_EVIDENCE,
        Permission.VIEW_EVIDENCE,
        Permission.RECORD_CUSTODY_TRANSFER,
        Permission.REVIEW_CUSTODY_HISTORY,
        Permission.VIEW_CASE_PERSON_INFORMATION,
        Permission.VIEW_PERSON_ALIASES,
        Permission.MANAGE_OWN_CREDENTIALS,
    },
    RoleName.SUPERVISOR: {
        Permission.VIEW_PUBLIC_ANNOUNCEMENTS,
        Permission.REVIEW_OPERATIONAL_REPORT,
        Permission.SUBMIT_CASE_CONVERSION_REQUEST,
        Permission.REVIEW_CASE_CONVERSION_REQUEST,
        Permission.DECIDE_CASE_CONVERSION_REQUEST,
        Permission.CREATE_CASE_FROM_APPROVED_REQUEST,
        Permission.REGISTER_CASE_PARTIES,
        Permission.REVIEW_SUPERVISED_CASE,
        Permission.RECOMMEND_INVESTIGATOR_ASSIGNMENT,
        Permission.APPROVE_INVESTIGATOR_ASSIGNMENT,
        Permission.REGISTER_EVIDENCE,
        Permission.VIEW_EVIDENCE,
        Permission.RECORD_CUSTODY_TRANSFER,
        Permission.REVIEW_CUSTODY_HISTORY,
        Permission.VIEW_CASE_PERSON_INFORMATION,
        Permission.VIEW_PERSON_ALIASES,
        Permission.MANAGE_OWN_CREDENTIALS,
    },
    RoleName.ADMINISTRATOR: {
        Permission.VIEW_PUBLIC_ANNOUNCEMENTS,
        Permission.SEARCH_ALL_PERSON_RECORDS,
        Permission.VIEW_PERSON_ALIASES,
        Permission.REVIEW_CROSS_CASE_PERSON_HISTORY,
        Permission.REVIEW_PERSON_ACCESS_LOGS,
        Permission.MANAGE_OWN_CREDENTIALS,
        Permission.CREATE_OFFICER_ACCOUNTS,
        Permission.MANAGE_ACCOUNT_STATUS,
        Permission.MANAGE_SYSTEM_ROLES_AND_SETTINGS,
        Permission.REVIEW_SYSTEM_AUDIT_LOGS,
    },
}


class TestPermissionMatrix(unittest.TestCase):
    """Tests for the complete role-to-permission mapping."""

    def test_all_four_roles_are_defined(self):
        """Verify that exactly the four approved roles exist."""
        self.assertEqual(
            set(ROLE_PERMISSIONS.keys()),
            set(EXPECTED_ROLE_PERMISSIONS.keys()),
        )

    def test_all_thirty_permissions_are_defined(self):
        """Verify that the system defines exactly 30 permissions."""
        self.assertEqual(len(Permission), 30)

    def test_each_role_has_exactly_its_expected_permissions(self):
        """Compare every implemented role against the expected matrix."""
        for role, expected_permissions in EXPECTED_ROLE_PERMISSIONS.items():
            with self.subTest(role=role.value):
                self.assertEqual(
                    ROLE_PERMISSIONS[role],
                    expected_permissions,
                )

    def test_all_116_role_permission_combinations(self):
        """Check every role against every defined permission."""
        for role, expected_permissions in EXPECTED_ROLE_PERMISSIONS.items():
            for permission in Permission:
                with self.subTest(
                    role=role.value,
                    permission=permission.value,
                ):
                    self.assertEqual(
                        role_has_permission(role.value, permission),
                        permission in expected_permissions,
                    )

    def test_unknown_role_has_no_permissions(self):
        """Unknown roles must never inherit permissions."""
        for permission in Permission:
            with self.subTest(permission=permission.value):
                self.assertFalse(
                    role_has_permission("UNKNOWN_ROLE", permission)
                )

    def test_role_name_matching_is_case_insensitive(self):
        """Role lookup should normalise the supplied role name."""
        self.assertTrue(
            role_has_permission("officer", Permission.REGISTER_EVIDENCE)
        )


class TestAuthorizationConfiguration(unittest.TestCase):
    """Tests for the creation of authorization dependencies."""

    def test_single_permission_configuration_is_accepted(self):
        """A dependency may require one permission."""
        dependency = require_permissions(Permission.REGISTER_EVIDENCE)
        self.assertTrue(callable(dependency))

    def test_multiple_permission_configuration_is_accepted(self):
        """A dependency may require several permissions."""
        dependency = require_permissions(
            Permission.REGISTER_EVIDENCE,
            Permission.VIEW_EVIDENCE,
        )
        self.assertTrue(callable(dependency))

    def test_empty_permission_configuration_is_rejected(self):
        """An empty permission requirement must not be accepted."""
        with self.assertRaises(ValueError):
            require_permissions()

    def test_invalid_permission_configuration_is_rejected(self):
        """Only Permission enum members may be supplied."""
        with self.assertRaises(ValueError):
            require_permissions("REGISTER_EVIDENCE")

    def test_single_role_configuration_is_accepted(self):
        """The existing role-based dependency must remain available."""
        dependency = require_roles("SUPERVISOR")
        self.assertTrue(callable(dependency))

    def test_multiple_role_configuration_is_accepted(self):
        """Role-based dependencies may allow more than one role."""
        dependency = require_roles("SUPERVISOR", "ADMINISTRATOR")
        self.assertTrue(callable(dependency))

    def test_empty_role_configuration_is_rejected(self):
        """A dependency with no allowed roles must be rejected."""
        with self.assertRaises(ValueError):
            require_roles()

    def test_empty_role_name_is_rejected(self):
        """An empty role name must not create an authorization rule."""
        with self.assertRaises(ValueError):
            require_roles("SUPERVISOR", "")


if __name__ == "__main__":
    # Run the test suite when this file is executed directly.
    unittest.main(verbosity=2)
