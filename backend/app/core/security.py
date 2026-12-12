"""
IPOS Security Utilities

This module provides password hashing and JWT access-token
creation and verification.

Security responsibilities:
1. Hash passwords using Argon2.
2. Verify submitted passwords against stored hashes.
3. Create signed JWT access tokens.
4. Verify JWT signatures and expiration.
5. Require and validate the claims needed by IPOS.
"""

# Import timezone-aware date and time utilities.
from datetime import datetime, timedelta, timezone

# Import PyJWT for creating and verifying JSON Web Tokens.
import jwt

# Import the validated application settings.
from backend.app.core.config import settings

# Import pwdlib's password hashing functionality.
from pwdlib import PasswordHash


# Create one reusable password-hashing instance.
# The recommended configuration selects Argon2.
password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Hash a plaintext password using Argon2.

    The returned hash contains the salt and hashing parameters.
    Store this value in account.password_hash.
    Never store the original plaintext password.
    """

    # Generate and return the secure password hash.
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    stored_password_hash: str,
) -> bool:
    """
    Verify a submitted password against its stored hash.

    Returns True if the password matches, otherwise False.
    """

    # Use pwdlib to perform the password verification.
    return password_hasher.verify(
        plain_password,
        stored_password_hash,
    )


def create_access_token(
    account_id: int,
    role: str,
) -> str:
    """
    Create a signed JWT access token.

    Claims:
        sub: Account ID represented as a string.
        role: Account role name.
        exp: Token expiration timestamp.

    The signing key and algorithm come from application settings.
    """

    # Record the current time in UTC.
    current_time = datetime.now(timezone.utc)

    # Calculate the token expiration time.
    expiration_time = current_time + timedelta(
        minutes=settings.access_token_expire_minutes
    )

    # Construct the JWT payload.
    payload = {
        "sub": str(account_id),
        "role": role,
        "exp": expiration_time,
    }

    # Retrieve the signing key without exposing the secret.
    signing_key = settings.jwt_secret_key.get_secret_value()

    # Sign the payload using the configured algorithm.
    return jwt.encode(
        payload,
        signing_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict:
    """
    Verify a JWT and validate the claims required by IPOS.

    PyJWT verifies the signature and expiration timestamp.

    This function additionally requires:
        sub: A positive integer account ID represented as a string.
        role: A non-empty role name of at most 30 characters.
        exp: A valid expiration timestamp.

    Invalid tokens raise a PyJWT InvalidTokenError subclass.
    """

    # Retrieve the private signing key.
    signing_key = settings.jwt_secret_key.get_secret_value()

    # Decode and verify the token.
    # Requiring these claims prevents incomplete tokens from
    # being treated as valid IPOS access tokens.
    payload = jwt.decode(
        token,
        signing_key,
        algorithms=[settings.jwt_algorithm],
        options={
            "require": ["sub", "role", "exp"],
        },
    )

    # Retrieve the account ID claim.
    subject = payload.get("sub")

    # The account ID must be a string containing decimal digits.
    if not isinstance(subject, str) or not subject.isdecimal():
        raise jwt.InvalidTokenError(
            "Invalid account identifier in access token."
        )

    # Convert the account ID to an integer.
    account_id = int(subject)

    # Account IDs must be positive.
    if account_id <= 0:
        raise jwt.InvalidTokenError(
            "Account identifier must be positive."
        )

    # Retrieve the role claim.
    role = payload.get("role")

    # A role must be a non-empty string within the database limit.
    if (
        not isinstance(role, str)
        or not role
        or role != role.strip()
        or len(role) > 30
    ):
        raise jwt.InvalidTokenError(
            "Invalid role in access token."
        )

    # Return the verified and validated claims.
    return payload
