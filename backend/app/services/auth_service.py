"""
IPOS Authentication Service

This module implements the core account authentication process.

Responsibilities:
1. Find accounts using their email addresses.
2. Verify submitted passwords using Argon2.
3. Reject inactive accounts.
4. Track consecutive failed login attempts.
5. Lock accounts after the configured failure threshold.
6. Reset failed attempts after successful login or expired lockout.
7. Retrieve the account's assigned role.
8. Generate a JWT after successful authentication.

Security considerations:
- Authentication failures use a generic error message.
- Passwords are never stored or logged in plaintext.
- Database row locking protects concurrent login attempts.
- Account updates are committed before authentication errors
  are raised, ensuring failed attempts are actually recorded.
- Lockout timestamps use UTC-naive datetimes because the
  existing MySQL DATETIME column has no timezone information.
"""

# Import UTC date and time utilities.
from datetime import datetime, timedelta, timezone

# Import a secure random-value generator.
import secrets

# Import SQLAlchemy query and session tools.
from sqlalchemy import select
from sqlalchemy.orm import Session

# Import the existing IPOS account and role models.
from backend.app.models.account import Account
from backend.app.models.role import Role

# Import existing password and JWT security functions.
from backend.app.core.security import (
    password_hasher,
    verify_password,
    create_access_token,
)

# Import application settings, including the lockout policy.
from backend.app.core.config import settings


# Use one generic message for every authentication failure.
# This prevents the login response from revealing whether
# an email exists, an account is inactive, or it is locked.
GENERIC_LOGIN_ERROR = "Invalid email or password."


# Generate a dummy Argon2 hash once when this module is imported.
# It is used when a submitted email does not match an account.
# This helps reduce timing differences between unknown accounts
# and existing accounts with incorrect passwords.
_DUMMY_PASSWORD = secrets.token_urlsafe(32)
_DUMMY_PASSWORD_HASH = password_hasher.hash(_DUMMY_PASSWORD)


class AuthenticationError(Exception):
    """
    Raised when an account cannot be authenticated.

    The API layer will later translate this exception into
    a generic HTTP 401 Unauthorized response.
    """

    pass


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> tuple[str, bool]:
    """
    Authenticate an account and return a signed JWT.

    Parameters:
        db:
            An active SQLAlchemy database session.

        email:
            The email address submitted during login.

        password:
            The submitted plaintext password.
            It is used only for verification.

    Returns:
        A signed JWT access token after successful authentication.

    Raises:
        AuthenticationError:
            If authentication fails.

    Transaction behaviour:
        The matching account row is locked while its authentication
        state is checked and updated.

        Failed-attempt updates are committed before the generic
        authentication exception is raised.
    """

    # Remove accidental whitespace around the submitted email.
    normalized_email = email.strip()

    # Obtain the current UTC time.
    # MySQL DATETIME does not store timezone information, so
    # convert the timestamp to UTC and remove timezone metadata.
    current_time = datetime.now(timezone.utc).replace(tzinfo=None)

    # Store the outcome of authentication.
    # This variable allows the transaction to finish normally
    # before an authentication exception is raised.
    authentication_failed = False

    # These variables will be populated only after successful login.
    authenticated_account_id = None
    role_name = None
    must_change_password = False

    # Begin a database transaction.
    with db.begin():

        # Retrieve the matching account and lock its database row.
        # FOR UPDATE prevents concurrent transactions from modifying
        # this account's failed-login state at the same time.
        account = db.execute(
            select(Account)
            .where(Account.email == normalized_email)
            .with_for_update()
        ).scalar_one_or_none()

        # Handle an email address that does not match an account.
        if account is None:

            # Perform Argon2 verification using a dummy hash.
            # This helps reduce timing differences that could reveal
            # whether an account exists.
            verify_password(
                password,
                _DUMMY_PASSWORD_HASH,
            )

            # Mark authentication as unsuccessful.
            authentication_failed = True

        else:

            # Verify the submitted password against the stored hash.
            password_is_valid = verify_password(
                password,
                account.password_hash,
            )

            # Reject accounts that have been deactivated.
            # A correct password cannot bypass this restriction.
            if not account.is_active:

                authentication_failed = True

            # Check whether the account is still within its lockout.
            elif (
                account.locked_until is not None
                and account.locked_until > current_time
            ):

                # Keep the existing lockout unchanged.
                authentication_failed = True

            else:

                # If the previous lockout has expired, reset the
                # old failure counter and remove the old timestamp.
                if (
                    account.locked_until is not None
                    and account.locked_until <= current_time
                ):

                    account.failed_attempts = 0
                    account.locked_until = None

                # Handle an incorrect password.
                if not password_is_valid:

                    # Record one additional consecutive failure.
                    account.failed_attempts += 1

                    # Check whether the configured failure limit
                    # has now been reached.
                    if (
                        account.failed_attempts
                        >= settings.max_failed_login_attempts
                    ):

                        # Calculate the end of the temporary lockout.
                        account.locked_until = (
                            current_time
                            + timedelta(
                                minutes=settings.account_lockout_minutes
                            )
                        )

                    # Mark the attempt as unsuccessful.
                    # Do not raise an exception inside the transaction.
                    authentication_failed = True

                else:

                    # The password is correct.
                    # Reset the consecutive failure counter.
                    account.failed_attempts = 0

                    # Remove any previous lockout timestamp.
                    account.locked_until = None

                    # Retrieve the account's assigned role.
                    # The foreign key ensures that the role exists.
                    role_name = db.execute(
                        select(Role.name)
                        .where(Role.role_id == account.role_id)
                    ).scalar_one()

                    # Save the account ID for JWT creation.
                    authenticated_account_id = account.account_id

                    must_change_password = bool(account.must_change_password)
    # The transaction has now completed successfully.
    # Any failed-attempt counter or lockout update has been committed.

    # Raise the generic error only after the transaction has finished.
    if authentication_failed:
        raise AuthenticationError(GENERIC_LOGIN_ERROR)

    # Create the JWT only after successful authentication.
    access_token = create_access_token(
        account_id=authenticated_account_id,
        role=role_name,
    )

    # Return the signed access token to the caller.
    return access_token, must_change_password
