"""
IPOS Central Permission Definitions.

This module contains the permission identifiers used throughout
the Integrated Police Operations System.

PURPOSE
-------
Roles identify the type of user.
Permissions identify the actions that a user may perform.

Keeping permission identifiers in one module provides:

1. Consistent permission names across API endpoints.
2. A central reference for the approved authorization matrix.
3. Easier authorization testing.
4. Less duplication of role definitions.
5. A foundation for later case-level authorization.

IMPORTANT
---------
This module only defines permissions and their general role
assignments. It does not authenticate users, access MySQL,
or grant case-specific access.

Case assignments, supervisory oversight, approval status and
separation-of-duties checks will be implemented separately.
"""

from enum import StrEnum


# =========================================================
# 1. IPOS ROLE IDENTIFIERS
# =========================================================

class RoleName(StrEnum):
    """
    Define the four existing IPOS database roles.

    These values must match the names stored in the MySQL role
    table. Do not create additional roles without an approved
    change to the project requirements.
    """

    CITIZEN = "CITIZEN"
    OFFICER = "OFFICER"
    SUPERVISOR = "SUPERVISOR"
    ADMINISTRATOR = "ADMINISTRATOR"


# =========================================================
# 2. IPOS PERMISSION IDENTIFIERS
# =========================================================

class Permission(StrEnum):
    """
    Define the individual operations protected by IPOS.

    Permission identifiers use descriptive names so that
    future API routes can clearly state what they require.
    """

    # -----------------------------------------------------
    # Civilian Portal permissions
    # -----------------------------------------------------

    REGISTER_CITIZEN_ACCOUNT = "register_citizen_account"
    SUBMIT_CIVILIAN_REPORT = "submit_civilian_report"
    VIEW_OWN_SUBMISSIONS = "view_own_submissions"
    VIEW_PUBLIC_ANNOUNCEMENTS = "view_public_announcements"

    # -----------------------------------------------------
    # Report and Case Management permissions
    # -----------------------------------------------------

    REGISTER_OPERATIONAL_REPORT = "register_operational_report"
    REVIEW_OPERATIONAL_REPORT = "review_operational_report"
    VIEW_OPERATIONAL_REPORT = "view_operational_report"

    SUBMIT_CASE_CONVERSION_REQUEST = "submit_case_conversion_request"
    REVIEW_CASE_CONVERSION_REQUEST = "review_case_conversion_request"
    DECIDE_CASE_CONVERSION_REQUEST = "decide_case_conversion_request"
    CREATE_CASE_FROM_APPROVED_REQUEST = "create_case_from_approved_request"

    REGISTER_CASE_PARTIES = "register_case_parties"
    UPDATE_ASSIGNED_CASE = "update_assigned_case"
    REVIEW_SUPERVISED_CASE = "review_supervised_case"

    RECOMMEND_INVESTIGATOR_ASSIGNMENT = "recommend_investigator_assignment"
    APPROVE_INVESTIGATOR_ASSIGNMENT = "approve_investigator_assignment"

    # -----------------------------------------------------
    # Evidence Management permissions
    # -----------------------------------------------------

    REGISTER_EVIDENCE = "register_evidence"
    VIEW_EVIDENCE = "view_evidence"
    RECORD_CUSTODY_TRANSFER = "record_custody_transfer"
    REVIEW_CUSTODY_HISTORY = "review_custody_history"

    # -----------------------------------------------------
    # Person Records permissions
    # -----------------------------------------------------

    VIEW_CASE_PERSON_INFORMATION = "view_case_person_information"
    SEARCH_ALL_PERSON_RECORDS = "search_all_person_records"
    VIEW_PERSON_ALIASES = "view_person_aliases"
    REVIEW_CROSS_CASE_PERSON_HISTORY = "review_cross_case_person_history"
    REVIEW_PERSON_ACCESS_LOGS = "review_person_access_logs"

    # -----------------------------------------------------
    # Account and System Administration permissions
    # -----------------------------------------------------

    MANAGE_OWN_CREDENTIALS = "manage_own_credentials"
    CREATE_OFFICER_ACCOUNTS = "create_officer_accounts"
    MANAGE_ACCOUNT_STATUS = "manage_account_status"
    MANAGE_SYSTEM_ROLES_AND_SETTINGS = "manage_system_roles_and_settings"
    REVIEW_SYSTEM_AUDIT_LOGS = "review_system_audit_logs"


# =========================================================
# 3. GENERAL ROLE-TO-PERMISSION ASSIGNMENTS
# =========================================================

# This mapping records general role permissions agreed in
# the IPOS authorization requirements baseline.
#
# It deliberately excludes case-specific decisions.
#
# For example:
# - An OFFICER may have permission to view case-related
#   person information in principle.
# - The officer must still be assigned to the relevant case.
#
# That second check will be implemented by a separate
# resource-level authorization dependency.

ROLE_PERMISSIONS: dict[RoleName, frozenset[Permission]] = {

    # -----------------------------------------------------
    # CITIZEN
    # -----------------------------------------------------

    RoleName.CITIZEN: frozenset({
        Permission.REGISTER_CITIZEN_ACCOUNT,
        Permission.SUBMIT_CIVILIAN_REPORT,
        Permission.VIEW_OWN_SUBMISSIONS,
        Permission.VIEW_PUBLIC_ANNOUNCEMENTS,
        Permission.MANAGE_OWN_CREDENTIALS,
    }),

    # -----------------------------------------------------
    # OFFICER
    # -----------------------------------------------------

    RoleName.OFFICER: frozenset({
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
    }),

    # -----------------------------------------------------
    # SUPERVISOR
    # -----------------------------------------------------

    RoleName.SUPERVISOR: frozenset({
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
    }),

    # -----------------------------------------------------
    # ADMINISTRATOR
    # -----------------------------------------------------

    RoleName.ADMINISTRATOR: frozenset({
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
    }),
}


# =========================================================
# 4. SAFE PERMISSION LOOKUP
# =========================================================

def role_has_permission(
    role_name: str,
    permission: Permission,
) -> bool:
    """
    Check whether a role has a general permission.

    Args:
        role_name:
            The current role retrieved from the database.

        permission:
            The permission being checked.

    Returns:
        True when the role has the permission.
        False when the role is unknown or lacks permission.

    SECURITY NOTE
    -------------
    This function does not authenticate the user.

    Call it only after obtaining the authenticated user's
    database-backed role through get_current_user().

    A True result does not bypass case-level restrictions.
    """

    # Convert the supplied database role into the defined
    # role enumeration. Unknown roles fail closed.
    try:
        normalized_role = RoleName(role_name.strip().upper())

    except (AttributeError, ValueError):
        return False

    # Look up the role's explicitly assigned permissions.
    permitted_actions = ROLE_PERMISSIONS.get(
        normalized_role,
        frozenset(),
    )

    # Return whether the requested permission is present.
    return permission in permitted_actions
