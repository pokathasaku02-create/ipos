"""Read-only service for officer access to operational reports."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.operational_report import OperationalReport
from backend.app.models.report_access import ReportAccess


def list_accessible_reports(
    db: Session,
    officer_account_id: int,
) -> list[OperationalReport]:
    """Return only reports with an active grant for this officer."""

    statement = (
        select(OperationalReport)
        .join(
            ReportAccess,
            ReportAccess.report_id == OperationalReport.report_id,
        )
        .where(
            ReportAccess.officer_account_id == officer_account_id,
            ReportAccess.revoked_at.is_(None),
        )
        .order_by(
            OperationalReport.created_at.desc(),
            OperationalReport.report_id.desc(),
        )
    )

    return list(db.execute(statement).scalars().all())


def get_accessible_report(
    db: Session,
    report_id: int,
    officer_account_id: int,
) -> OperationalReport:
    """Return one report only when this officer has an active grant."""

    statement = (
        select(OperationalReport)
        .join(
            ReportAccess,
            ReportAccess.report_id == OperationalReport.report_id,
        )
        .where(
            OperationalReport.report_id == report_id,
            ReportAccess.officer_account_id == officer_account_id,
            ReportAccess.revoked_at.is_(None),
        )
    )

    report = db.execute(statement).scalar_one_or_none()

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Operational report not found.",
        )

    return report
