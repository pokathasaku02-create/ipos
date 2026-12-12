"""
IPOS Citizen Report Service.

Handles citizen-submitted reports and retrieval of a citizen's
own submissions. Report creation and audit logging are atomic.
"""

from fastapi import HTTPException, Request, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.schemas.operational_report import OperationalReportCreate
from backend.app.services.report_service import generate_report_reference


def submit_citizen_report(
    db: Session,
    report_data: OperationalReportCreate,
    submitted_by_account_id: int,
    request: Request,
) -> OperationalReport:
    """
    Submit a report on behalf of the authenticated citizen.

    The account ID must be supplied by the authenticated backend
    identity, never accepted from the citizen's request body.
    """

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

    report = OperationalReport(
        report_reference=generate_report_reference(),
        source_type="CITIZEN",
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
        db.add(report)
        db.flush()

        audit_event = AuditLog(
            actor_id=submitted_by_account_id,
            action="CIVILIAN_REPORT_SUBMITTED",
            entity_type="OPERATIONAL_REPORT",
            entity_id=str(report.report_id),
            ip_address=client_ip,
            details={
                "report_reference": report.report_reference,
                "source_type": "CITIZEN",
                "initial_status": "PENDING_TRIAGE",
            },
        )

        db.add(audit_event)
        db.commit()
        db.refresh(report)

        return report

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The report could not be submitted because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The report could not be submitted.",
        ) from exc

    except Exception:
        db.rollback()
        raise


def list_own_citizen_reports(
    db: Session,
    citizen_account_id: int,
) -> list[OperationalReport]:
    """
    Return only reports submitted by the authenticated citizen.
    """

    try:
        return (
            db.query(OperationalReport)
            .filter(
                OperationalReport.submitted_by_account_id
                == citizen_account_id,
                OperationalReport.source_type == "CITIZEN",
            )
            .order_by(OperationalReport.created_at.desc())
            .all()
        )

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Your reports could not be retrieved.",
        ) from exc
