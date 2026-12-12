# backend/app/services/password_service.py

"""
IPOS Password Management Service.

Changes an authenticated account's password securely.

Security controls:
- Locks the account row during the operation.
- Verifies the existing password using Argon2.
- Rejects reuse of the current password.
- Hashes the replacement password using Argon2.
- Clears the mandatory password-change flag.
- Records a password-change audit event.
- Never stores passwords or password hashes in audit details.
- Commits the account update and audit event atomically.
"""

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.security import hash_password, verify_password
from backend.app.models.account import Account
from backend.app.models.audit_log import AuditLog


def change_password(
    db: Session,
    account_id: int,
    current_password: str,
    new_password: str,
    request: Request,
) -> dict:
    """
    Change an authenticated account's password.

    The caller must authenticate the account before invoking this
    service. The account ID must come from the authenticated user,
    never from client-supplied request data.
    """

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

    try:
        # Lock the account row to prevent concurrent password updates.
        account = db.execute(
            select(Account)
            .where(Account.account_id == account_id)
            .with_for_update()
        ).scalar_one_or_none()

        if account is None or not account.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The account is unavailable.",
            )

        # Verify the supplied current password.
        if not verify_password(
            current_password,
            account.password_hash,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The current password is incorrect.",
            )

        # Prevent changing the password to its existing value.
        if verify_password(
            new_password,
            account.password_hash,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The new password must differ from the current password.",
            )

        # Generate the new Argon2 password hash.
        account.password_hash = hash_password(new_password)

        # Capture the original state before clearing the flag.
        was_mandatory_change = bool(account.must_change_password)

        # Allow normal application access after a successful change.
        account.must_change_password = False

        # Clear any previous login failure or lockout state.
        account.failed_attempts = 0
        account.locked_until = None

        # Record the successful password change.
        # Never include either password or its hash in this event.
        db.add(
            AuditLog(
                actor_id=account.account_id,
                action="PASSWORD_CHANGED",
                entity_type="ACCOUNT",
                entity_id=str(account.account_id),
                ip_address=client_ip,
                details={
                    "mandatory_change_completed": was_mandatory_change,
                },
            )
        )

        # Commit both changes in the same database transaction.
        db.commit()

        return {
            "message": "Password changed successfully.",
            "must_change_password": False,
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The password could not be changed.",
        ) from exc

    except Exception:
        db.rollback()
        raise
