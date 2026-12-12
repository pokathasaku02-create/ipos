"""Transactional service for granting and revoking report access."""

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.account import Account
from backend.app.models.audit_log import AuditLog
from backend.app.models.officer import Officer
from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_access import ReportAccess
from backend.app.models.role import Role
from backend.app.schemas.report_access import ReportAccessGrantCreate


def _client_ip(request: Request) -> str | None:
    """Return the connecting client's IP address when available."""
    return request.client.host if request.client is not None else None


def grant_report_access(
    db: Session,
    report_id: int,
    grant_data: ReportAccessGrantCreate,
    granted_by_account_id: int,
    request: Request,
) -> ReportAccess:
    """Grant an active officer access to a report assigned to their station."""

    try:
        report = db.execute(
            select(OperationalReport)
            .where(OperationalReport.report_id == report_id)
            .with_for_update()
        ).scalar_one_or_none()

        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operational report not found.",
            )

        if report.station_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Report access cannot be granted before station assignment.",
            )

        # The recipient must be an active account with the OFFICER role
        # and a matching record in the officer table.
        recipient = db.execute(
            select(Account, Officer)
            .join(Officer, Officer.account_id == Account.account_id)
            .join(Role, Role.role_id == Account.role_id)
            .where(
                Account.account_id == grant_data.officer_account_id,
                Account.is_active.is_(True),
                Role.name == "OFFICER",
            )
        ).first()

        if recipient is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="The selected active officer account was not found.",
            )

        account, officer = recipient

        if officer.station_id != report.station_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access can only be granted to an officer assigned to the report's responsible station.",
            )

        existing_access = db.execute(
            select(ReportAccess)
            .where(
                ReportAccess.report_id == report_id,
                ReportAccess.officer_account_id == account.account_id,
                ReportAccess.revoked_at.is_(None),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if existing_access is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This officer already has active access to the report.",
            )

        access = ReportAccess(
            report_id=report.report_id,
            officer_account_id=account.account_id,
            granted_by_account_id=granted_by_account_id,
        )
        db.add(access)
        db.flush()

        db.add(
            AuditLog(
                actor_id=granted_by_account_id,
                action="OPERATIONAL_REPORT_ACCESS_GRANTED",
                entity_type="OPERATIONAL_REPORT",
                entity_id=str(report.report_id),
                ip_address=_client_ip(request),
                details={
                    "report_reference": report.report_reference,
                    "report_access_id": access.report_access_id,
                    "officer_account_id": account.account_id,
                    "officer_station_id": officer.station_id,
                    "report_station_id": report.station_id,
                    "reason": grant_data.reason,
                },
            )
        )

        db.commit()
        db.refresh(access)
        return access

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report access could not be granted because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Report access could not be granted.",
        ) from exc

    except Exception:
        db.rollback()
        raise


def revoke_report_access(
    db: Session,
    report_id: int,
    officer_account_id: int,
    revoked_by_account_id: int,
    request: Request,
) -> ReportAccess:
    """Revoke an officer's active access without deleting its history."""

    try:
        report = db.execute(
            select(OperationalReport)
            .where(OperationalReport.report_id == report_id)
            .with_for_update()
        ).scalar_one_or_none()

        if report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Operational report not found.",
            )

        access = db.execute(
            select(ReportAccess)
            .where(
                ReportAccess.report_id == report_id,
                ReportAccess.officer_account_id == officer_account_id,
                ReportAccess.revoked_at.is_(None),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if access is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active access grant was found for this officer and report.",
            )

        # MySQL supplies the revocation timestamp. Both fields are
        # written together to satisfy the database CHECK constraint.
        from sqlalchemy import func

        access.revoked_by_account_id = revoked_by_account_id
        access.revoked_at = db.execute(
            select(func.current_timestamp(3))
        ).scalar_one()

        db.add(
            AuditLog(
                actor_id=revoked_by_account_id,
                action="OPERATIONAL_REPORT_ACCESS_REVOKED",
                entity_type="OPERATIONAL_REPORT",
                entity_id=str(report.report_id),
                ip_address=_client_ip(request),
                details={
                    "report_reference": report.report_reference,
                    "report_access_id": access.report_access_id,
                    "officer_account_id": officer_account_id,
                },
            )
        )

        db.commit()
        db.refresh(access)
        return access

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Report access could not be revoked because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Report access could not be revoked.",
        ) from exc

    except Exception:
        db.rollback()
        raise
