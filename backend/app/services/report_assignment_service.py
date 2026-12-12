"""
IPOS Operational Report Assignment Service.

Assigns an operational report to a station and records the
assignment history and audit event atomically.
"""

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.audit_log import AuditLog
from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_station_assignment import ReportStationAssignment
from backend.app.models.station import Station
from backend.app.schemas.operational_report import ReportStationAssignmentCreate


def assign_report_to_station(
    db: Session,
    report_id: int,
    assignment_data: ReportStationAssignmentCreate,
    assigned_by_account_id: int,
    request: Request,
) -> ReportStationAssignment:
    """
    Assign an unassigned report to a station.

    The report status update, assignment-history insertion, and
    audit-event insertion are committed in one transaction.
    """

    client_ip = (
        request.client.host
        if request.client is not None
        else None
    )

    try:
        # Lock the report so concurrent assignment requests cannot
        # both proceed using the same initial report state.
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

        # Only reports awaiting triage or already under review may
        # receive their first station assignment.
        if report.status not in {"PENDING_TRIAGE", "UNDER_REVIEW"}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This report is not in a state that allows station assignment.",
            )

        if report.station_id is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This report already has a responsible station.",
            )

        # Check assignment history as well as the report's current
        # station field. This prevents silently creating a second
        # active assignment if the records are inconsistent.
        active_assignment = db.execute(
            select(ReportStationAssignment)
            .where(
                ReportStationAssignment.report_id == report_id,
                ReportStationAssignment.ended_at.is_(None),
            )
            .with_for_update()
        ).scalar_one_or_none()

        if active_assignment is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This report already has an active station assignment.",
            )

        station = db.execute(
            select(Station).where(
                Station.station_id == assignment_data.station_id
            )
        ).scalar_one_or_none()

        if station is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="The selected station does not exist.",
            )

        previous_status = report.status

        # Update the report's current responsible station and status.
        report.station_id = station.station_id
        report.status = "ASSIGNED"

        # Preserve the assignment as a separate history record.
        assignment = ReportStationAssignment(
            report_id=report.report_id,
            station_id=station.station_id,
            assigned_by_account_id=assigned_by_account_id,
            assignment_reason=assignment_data.assignment_reason,
        )
        db.add(assignment)
        db.flush()

        # Record the operation in the append-only audit log.
        db.add(
            AuditLog(
                actor_id=assigned_by_account_id,
                action="OPERATIONAL_REPORT_STATION_ASSIGNED",
                entity_type="OPERATIONAL_REPORT",
                entity_id=str(report.report_id),
                ip_address=client_ip,
                details={
                    "report_reference": report.report_reference,
                    "previous_status": previous_status,
                    "new_status": "ASSIGNED",
                    "previous_station_id": None,
                    "new_station_id": station.station_id,
                    "station_name": station.name,
                    "assignment_reason": assignment_data.assignment_reason,
                },
            )
        )

        # Commit all three changes together.
        db.commit()
        db.refresh(assignment)

        return assignment

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The station assignment could not be completed because of a data conflict.",
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The station assignment could not be completed.",
        ) from exc

    except Exception:
        db.rollback()
        raise
