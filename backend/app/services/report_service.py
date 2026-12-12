"""
IPOS Operational Report Service.

Implements officer report registration and its corresponding
audit event. Report and audit records are committed atomically.
"""

from datetime import datetime, timezone
import secrets

from fastapi import HTTPException, status, Request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.operational_report import OperationalReport
from backend.app.models.audit_log import AuditLog
from backend.app.schemas.operational_report import (
    OperationalReportCreate,
)


def generate_report_reference() -> str:
    """
    Generate a human-readable, unique report reference.

    Format:
        IPOS-RPT-YYYYMMDD-XXXXXXXXXX

    The database unique constraint remains the final authority
    for preventing duplicate references.
    """
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_part = secrets.token_hex(5).upper()

    return f"IPOS-RPT-{date_part}-{random_part}"


def register_operational_report(
    db: Session,
    report_data: OperationalReportCreate,
    submitted_by_account_id: int,
    request: Request,
) -> OperationalReport:
    """
    Register an officer report and create its audit event.

    Both records are committed in the same database transaction.
    If either database operation fails, the transaction is rolled back.
    """

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

    report = OperationalReport(
        report_reference=generate_report_reference(),
        source_type="OFFICER",
        submitted_by_account_id=submitted_by_account_id,
        report_title=report_data.report_title,
        description=report_data.description,
        incident_datetime=report_data.incident_datetime,
        incident_location=report_data.incident_location,
        station_id=None,
        status="PENDING_TRIAGE",
        rejection_reason=None,
    )

    try:
        # Add the report and obtain its database-generated ID.
        db.add(report)
        db.flush()

        # Create the corresponding append-only audit event.
        audit_event = AuditLog(
            actor_id=submitted_by_account_id,
            action="OPERATIONAL_REPORT_REGISTERED",
            entity_type="OPERATIONAL_REPORT",
            entity_id=str(report.report_id),
            ip_address=client_ip,
            details={
                "report_reference": report.report_reference,
                "source_type": "OFFICER",
                "initial_status": "PENDING_TRIAGE",
            },
        )

        db.add(audit_event)

        # Commit both inserts together.
        db.commit()

        # Reload generated values before returning the report.
        db.refresh(report)

        return report

    except IntegrityError as exc:
        db.rollback()

        # Do not expose database errors or internal SQL details.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The report could not be registered because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()

        # A failed audit insert must also roll back the report.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The report could not be registered.",
        ) from exc

    except Exception:
        db.rollback()
        raise
