"""
IPOS Operational Report Review Service.

Allows an authorised supervisor to move a report from
PENDING_TRIAGE to UNDER_REVIEW and records the audit event atomically.
"""

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport


def review_operational_report(
    db: Session,
    report_id: int,
    reviewed_by_account_id: int,
    request: Request,
) -> OperationalReport:
    """Move a pending report into supervisor review."""

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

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

        if report.status != "PENDING_TRIAGE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only reports awaiting triage can be moved into review.",
            )

        previous_status = report.status
        report.status = "UNDER_REVIEW"

        db.add(
            AuditLog(
                actor_id=reviewed_by_account_id,
                action="OPERATIONAL_REPORT_REVIEW_STARTED",
                entity_type="OPERATIONAL_REPORT",
                entity_id=str(report.report_id),
                ip_address=client_ip,
                details={
                    "report_reference": report.report_reference,
                    "previous_status": previous_status,
                    "new_status": "UNDER_REVIEW",
                },
            )
        )

        db.commit()
        db.refresh(report)

        return report

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The report review could not be completed because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The report review could not be completed.",
        ) from exc

    except Exception:
        db.rollback()
        raise
