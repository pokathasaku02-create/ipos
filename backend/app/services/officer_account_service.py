# backend/app/services/officer_account_service.py
"""
IPOS Officer Account Service.

Creates a person, officer account, officer profile, and corresponding
audit event in one database transaction.
"""

import secrets

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.security import hash_password
from backend.app.models import Account, AuditLog, Officer, Person, Role, Station
from backend.app.schemas.officer_account import OfficerAccountCreate


def create_officer_account(
    db: Session,
    officer_data: OfficerAccountCreate,
    created_by_account_id: int,
    request: Request,
) -> dict:
    """
    Create an officer account and return its initial password once.

    The person, account, officer profile, and audit event are committed
    atomically. The plaintext password is never stored in the database
    or audit event.
    """

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

    initial_password = secrets.token_urlsafe(32)

    try:
        officer_role = db.execute(
            select(Role).where(Role.name == "OFFICER")
        ).scalar_one_or_none()

        if officer_role is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="The officer role is not configured.",
            )

        station = db.execute(
            select(Station).where(
                Station.station_id == officer_data.station_id
            )
        ).scalar_one_or_none()

        if station is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="The selected police station does not exist.",
            )

        existing_email = db.execute(
            select(Account.account_id).where(
                Account.email == officer_data.email
            )
        ).first()

        if existing_email is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email address is already registered.",
            )

        existing_service_number = db.execute(
            select(Officer.officer_id).where(
                Officer.service_number == officer_data.service_number
            )
        ).first()

        if existing_service_number is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This officer service number is already registered.",
            )

        person = Person(
            first_name=officer_data.first_name,
            last_name=officer_data.last_name,
            national_id=officer_data.national_id,
            date_of_birth=officer_data.date_of_birth,
            place_of_stay=officer_data.place_of_stay,
            phone=officer_data.phone,
        )

        db.add(person)
        db.flush()

        password_hash = hash_password(initial_password)

        account = Account(
            person_id=person.person_id,
            role_id=officer_role.role_id,
            email=officer_data.email,
            password_hash=password_hash,
            is_active=True,
            must_change_password=True,
        )

        db.add(account)
        db.flush()

        officer = Officer(
            account_id=account.account_id,
            station_id=station.station_id,
            service_number=officer_data.service_number,
            officer_rank=officer_data.officer_rank,
            specialisation=officer_data.specialisation,
        )

        db.add(officer)
        db.flush()

        audit_event = AuditLog(
            actor_id=created_by_account_id,
            action="OFFICER_ACCOUNT_CREATED",
            entity_type="ACCOUNT",
            entity_id=str(account.account_id),
            ip_address=client_ip,
            details={
                "person_id": person.person_id,
                "officer_id": officer.officer_id,
                "station_id": station.station_id,
                "service_number": officer.service_number,
                "role": "OFFICER",
            },
        )

        db.add(audit_event)

        db.commit()

        db.refresh(person)
        db.refresh(account)
        db.refresh(officer)

        return {
            "account_id": account.account_id,
            "person_id": person.person_id,
            "officer_id": officer.officer_id,
            "first_name": person.first_name,
            "last_name": person.last_name,
            "email": account.email,
            "station_id": officer.station_id,
            "service_number": officer.service_number,
            "officer_rank": officer.officer_rank,
            "specialisation": officer.specialisation,
            "duty_status": officer.duty_status,
            "initial_password": initial_password,
        }

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "The officer account could not be created because "
                "one or more records conflict with existing data."
            ),
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The officer account could not be created.",
        ) from exc

    except Exception:
        db.rollback()
        raise
