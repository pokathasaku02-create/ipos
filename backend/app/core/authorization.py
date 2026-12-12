"""
IPOS Role-Based Access Control and Permission Authorization.

This module provides two reusable FastAPI dependencies:

1. require_roles()
   Restricts an endpoint to explicitly permitted roles.

2. require_permissions()
   Restricts an endpoint to users whose roles possess
   every permission required by that endpoint.

Both dependencies rely on get_current_user(), which authenticates
the request and retrieves the user's current role from the database.

IMPORTANT:
These checks establish role-level authorization. They do not replace
additional resource-level checks, such as verifying that an officer
is assigned to the case they are attempting to access.
"""

from typing import Callable

from fastapi import Depends, HTTPException, status

from backend.app.core.dependencies import (
    AuthenticatedUser,
    get_current_user,
)
from backend.app.core.permissions import (
    Permission,
    role_has_permission,
)


def require_roles(*allowed_roles: str) -> Callable:
    """
    Create a dependency that allows only the specified roles.

    Example:
        Depends(require_roles("SUPERVISOR", "ADMINISTRATOR"))

    The role names are normalized to uppercase so that accidental
    differences in capitalization do not cause authorization errors.
    """

    # Reject an empty configuration because an endpoint must
    # explicitly declare at least one permitted role.
    if not allowed_roles:
        raise ValueError("At least one allowed role must be specified.")

    # Validate every supplied role before normalizing anything.
    # Rejecting the entire configuration prevents an invalid entry
    # from being silently discarded.
    for role in allowed_roles:

        # Role names must be strings.
        if not isinstance(role, str):
            raise ValueError("Every allowed role must be a string.")

        # Empty and whitespace-only role names are configuration errors.
        if not role.strip():
            raise ValueError("Allowed role names cannot be empty.")

    # Normalize the validated role names once, when this dependency
    # is created, rather than repeating this work on every request.
    normalized_roles = frozenset(
        role.strip().upper()
        for role in allowed_roles
    )

    # Define the dependency FastAPI will execute for each request.
    def role_checker(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        """
        Confirm that the authenticated user's role is permitted.

        Return the authenticated user when access is allowed.
        Otherwise, stop the request with HTTP 403.
        """

        # Compare the user's database-backed role with the allowed roles.
        if current_user.role_name.upper() not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )

        return current_user

    # Return the configured dependency to FastAPI.
    return role_checker


def require_permissions(
    *required_permissions: Permission,
) -> Callable:
    """
    Create a dependency requiring every specified permission.

    Example:
        Depends(
            require_permissions(
                Permission.REGISTER_EVIDENCE,
                Permission.VIEW_EVIDENCE,
            )
        )

    ALL-of semantics apply:
    if an endpoint declares multiple permissions, the user's role
    must possess every one of them.

    Only Permission enum members are accepted. This prevents
    misspelled or undefined permission names from silently entering
    an endpoint's authorization configuration.
    """

    # An empty permission requirement would accidentally create
    # an endpoint that allows every authenticated user.
    if not required_permissions:
        raise ValueError(
            "At least one required permission must be specified."
        )

    # Reject plain strings and other values. Callers must use the
    # centrally defined Permission enum.
    if any(
        not isinstance(permission, Permission)
        for permission in required_permissions
    ):
        raise ValueError(
            "Every required permission must be a Permission enum member."
        )

    # Remove duplicate permissions while keeping the configuration
    # immutable for the lifetime of this dependency.
    permissions_to_check = frozenset(required_permissions)

    # Define the dependency FastAPI executes for each request.
    def permission_checker(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        """
        Check the authenticated user's role against the central
        role-permission mapping.

        Return the authenticated user only if every required
        permission is granted.
        """

        # Check each required permission against the user's current
        # database-backed role.
        for permission in permissions_to_check:

            # role_has_permission() returns False for unknown roles
            # and for permissions not assigned to the role.
            if not role_has_permission(
                current_user.role_name,
                permission,
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to perform this action.",
                )

        # All required permissions are present, so access is allowed.
        return current_user

    # Return the configured dependency to FastAPI.
    return permission_checker
