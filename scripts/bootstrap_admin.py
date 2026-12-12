# scripts/bootstrap_admin.py
#!/usr/bin/env python3
"""
IPOS development-only initial administrator bootstrap.

Creates a development station, person, administrator account,
and append-only audit event in one database transaction.

This script must never be used in production.
"""

import getpass
import sys

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select, text

from backend.app.core.config import settings
from backend.app.core.security import hash_password
from backend.app.db.session import SessionLocal, engine
from backend.app.models import Account, AuditLog, Person, Role, Station
from backend.app.schemas.auth import EmailAddress


LOCK_NAME = "ipos_initial_admin_bootstrap"
email_adapter = TypeAdapter(EmailAddress)


def prompt_required(label: str, maximum_length: int) -> str:
    """Prompt for a required value and enforce its database length."""

    while True:
        value = input(f"{label}: ").strip()

        if not value:
            print("This field is required.")
            continue

        if len(value) > maximum_length:
            print(f"Maximum length is {maximum_length} characters.")
            continue

        return value


def prompt_email() -> str:
    """Apply the existing IPOS email field constraints."""

    while True:
        email = input("Administrator email: ").strip()

        try:
            return email_adapter.validate_python(email)
        except ValidationError:
            print("Email must contain between 3 and 254 characters.")


def prompt_password() -> str:
    """Prompt securely for the initial administrator password."""

    while True:
        password = getpass.getpass(
            "Administrator password (minimum 12 characters): "
        )

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            continue

        if len(password) > 1024:
            print("Password is too long.")
            continue

        confirmation = getpass.getpass("Confirm administrator password: ")

        if password != confirmation:
            print("Passwords do not match.")
            continue

        return password


def main() -> int:
    """Create the initial administrator in development."""

    if settings.app_env.strip().lower() != "development":
        print("ERROR: This bootstrap is permitted only in development.")
        return 1

    print("IPOS Initial Administrator Bootstrap")
    print("------------------------------------")
    print(f"Environment: {settings.app_env}")
    print(f"Database: {settings.db_name}")
    print()

    first_name = prompt_required("Administrator first name", 100)
    last_name = prompt_required("Administrator last name", 100)
    email = prompt_email()

    station_name = prompt_required("Development station name", 100)
    district = prompt_required("Development station district", 50)

    password = prompt_password()

    lock_connection = None
    lock_acquired = False
    db = None

    try:
        # Use a dedicated connection for the advisory lock.
        # This connection remains pinned until the lock is released.
        lock_connection = engine.connect()

        lock_result = lock_connection.execute(
            text("SELECT GET_LOCK(:lock_name, 5)"),
            {"lock_name": LOCK_NAME},
        ).scalar_one_or_none()

        if lock_result != 1:
            print("ERROR: Could not acquire the administrator bootstrap lock.")
            return 1

        lock_acquired = True

        # Start the actual database transaction.
        db = SessionLocal()

        # Verify that the administrator role exists.
        admin_role = db.execute(
            select(Role).where(Role.name == "ADMINISTRATOR")
        ).scalar_one_or_none()

        if admin_role is None:
            print("ERROR: ADMINISTRATOR role does not exist.")
            db.rollback()
            return 1

        # Refuse to create a second administrator, even if the
        # existing administrator account is inactive.
        existing_admin = db.execute(
            select(Account.account_id)
            .where(Account.role_id == admin_role.role_id)
            .limit(1)
        ).first()

        if existing_admin is not None:
            print("ERROR: An administrator account already exists.")
            db.rollback()
            return 1

        # Check for duplicate email.
        existing_account = db.execute(
            select(Account.account_id)
            .where(Account.email == email)
        ).first()

        if existing_account is not None:
            print("ERROR: This email address is already registered.")
            db.rollback()
            return 1

        # Check for duplicate station name.
        existing_station = db.execute(
            select(Station.station_id)
            .where(Station.name == station_name)
        ).first()

        if existing_station is not None:
            print("ERROR: This station name already exists.")
            db.rollback()
            return 1

        # Create the development station.
        station = Station(
            name=station_name,
            district=district,
        )
        db.add(station)
        db.flush()

        # Create the administrator's person record.
        person = Person(
            first_name=first_name,
            last_name=last_name,
        )
        db.add(person)
        db.flush()

        # Hash the password using IPOS's existing Argon2 implementation.
        password_hash = hash_password(password)
        password = None

        account = Account(
            person_id=person.person_id,
            role_id=admin_role.role_id,
            email=email,
            password_hash=password_hash,
            is_active=True,
        )
        db.add(account)
        db.flush()

        # Record the initial bootstrap.
        # actor_id is NULL because no administrator exists yet.
        audit_event = AuditLog(
            actor_id=None,
            action="INITIAL_ADMIN_BOOTSTRAP",
            entity_type="ACCOUNT",
            entity_id=str(account.account_id),
            details={
                "role": "ADMINISTRATOR",
                "station_id": station.station_id,
                "station_name": station.name,
                "environment": settings.app_env,
                "bootstrap_method": "DEVELOPMENT_CLI",
            },
        )
        db.add(audit_event)

        # Save all records atomically.
        account_id = account.account_id
        person_id = person.person_id
        station_id = station.station_id

        db.commit()

        print()
        print("Initial administrator created successfully.")
        print(f"Account ID: {account_id}")
        print(f"Person ID: {person_id}")
        print(f"Station ID: {station_id}")
        print(f"Administrator email: {email}")
        print("Password: not displayed.")

        return 0

    except Exception:
        if db is not None:
            db.rollback()

        print("ERROR: Bootstrap failed. Database changes were rolled back.")
        raise

    finally:
        password = None

        if db is not None:
            db.close()

        # Release the lock using the SAME connection that acquired it.
        if lock_acquired and lock_connection is not None:
            try:
                release_result = lock_connection.execute(
                    text("SELECT RELEASE_LOCK(:lock_name)"),
                    {"lock_name": LOCK_NAME},
                ).scalar_one_or_none()

                if release_result != 1:
                    print("WARNING: Advisory lock release was not confirmed.")
                    lock_connection.invalidate()

            except Exception:
                print("WARNING: Could not confirm advisory lock release.")
                lock_connection.invalidate()

        if lock_connection is not None:
            lock_connection.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nBootstrap cancelled.")
        sys.exit(130)
