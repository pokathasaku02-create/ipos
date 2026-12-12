# backend/app/core/dependencies.py

"""
IPOS Authentication Dependencies

Responsibilities:
1. Extract and validate bearer tokens.
2. Verify JWT signatures, expiration and required claims.
3. Retrieve the account and current role from MySQL.
4. Reject missing, invalid or inactive accounts.
5. Enforce mandatory password changes before normal access.
6. Provide a restricted dependency for changing a password.

The database is authoritative for account status, role and
mandatory password-change status.
"""

from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.dependencies import get_db
from backend.app.models.account import Account
from backend.app.models.role import Role
from backend.app.core.security import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Safe representation of an authenticated IPOS account."""

    account_id: int
    person_id: int
    email: str
    role_name: str
    must_change_password: bool = False


def _authenticate_request(
    credentials: HTTPAuthorizationCredentials | None,
    db: Session,
    allow_password_change: bool,
) -> AuthenticatedUser:
    """
    Validate a request and retrieve its current database identity.

    When allow_password_change is False, accounts with a pending
    mandatory password change cannot access protected functionality.
    """

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
        account_id = int(payload["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = db.execute(
        select(Account, Role.name)
        .join(
            Role,
            Account.role_id == Role.role_id,
        )
        .where(Account.account_id == account_id)
    ).one_or_none()

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    account, current_role_name = result

    if not account.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if account.must_change_password and not allow_password_change:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Password change required before accessing this resource.",
        )

    return AuthenticatedUser(
        account_id=account.account_id,
        person_id=account.person_id,
        email=account.email,
        role_name=current_role_name,
        must_change_password=account.must_change_password,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    """
    Authenticate a user for normal protected application access.

    Accounts requiring a mandatory password change are rejected.
    """

    return _authenticate_request(
        credentials=credentials,
        db=db,
        allow_password_change=False,
    )


def get_current_user_for_password_change(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    """
    Authenticate a user while allowing a mandatory password change.

    This dependency must only be used by password-management endpoints.
    """

    return _authenticate_request(
        credentials=credentials,
        db=db,
        allow_password_change=True,
    )
