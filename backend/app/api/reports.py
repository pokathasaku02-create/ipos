"""
IPOS Operational Reports API.

Provides protected endpoints for operational report registration.
"""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.app.core.authorization import require_permissions, require_roles
from backend.app.core.dependencies import AuthenticatedUser
from backend.app.core.permissions import Permission
from backend.app.db.dependencies import get_db
from backend.app.schemas.operational_report import (
    OperationalReportCreate,
    OperationalReportResponse,
    ReportStationAssignmentCreate,
    ReportStationAssignmentResponse,
)
from backend.app.schemas.report_access import (
    ReportAccessGrantCreate,
    ReportAccessResponse,
)
from backend.app.services.report_assignment_service import (
    assign_report_to_station,
)
from backend.app.services.report_review_service import (
    review_operational_report,
)
from backend.app.services.report_service import (
    register_operational_report,
)
from backend.app.services.citizen_report_service import (
    submit_citizen_report,
    list_own_citizen_reports,
)
from backend.app.services.report_access_service import (
    grant_report_access,
    revoke_report_access,
)
from backend.app.services.report_view_service import (
    get_accessible_report,
    list_accessible_reports,
)


router = APIRouter(
    prefix="/reports",
    tags=["Operational Reports"],
)


@router.post(
    "",
    response_model=OperationalReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_operational_report(
    report_data: OperationalReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.REGISTER_OPERATIONAL_REPORT)
    ),
) -> OperationalReportResponse:
    """
    Register an operational report as an authorised officer.

    The submitter identity and report source are determined by
    the backend, not supplied by the client.
    """

    report = register_operational_report(
        db=db,
        report_data=report_data,
        submitted_by_account_id=current_user.account_id,
        request=request,
    )

    return OperationalReportResponse.model_validate(report)



@router.post(
    "/citizen",
    response_model=OperationalReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_citizen_report(
    report_data: OperationalReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.SUBMIT_CIVILIAN_REPORT)
    ),
) -> OperationalReportResponse:
    """Submit a report as the authenticated citizen."""

    report = submit_citizen_report(
        db=db,
        report_data=report_data,
        submitted_by_account_id=current_user.account_id,
        request=request,
    )

    return OperationalReportResponse.model_validate(report)


@router.get(
    "/mine",
    response_model=list[OperationalReportResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_citizen_reports(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.VIEW_OWN_SUBMISSIONS)
    ),
) -> list[OperationalReportResponse]:
    """List only reports submitted by the authenticated citizen."""

    reports = list_own_citizen_reports(
        db=db,
        citizen_account_id=current_user.account_id,
    )

    return [
        OperationalReportResponse.model_validate(report)
        for report in reports
    ]


@router.get(
    "",
    response_model=list[OperationalReportResponse],
    status_code=status.HTTP_200_OK,
)
def list_accessible_operational_reports(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.VIEW_OPERATIONAL_REPORT)
    ),
) -> list[OperationalReportResponse]:
    """List reports for which the authenticated officer has active access."""

    reports = list_accessible_reports(
        db=db,
        officer_account_id=current_user.account_id,
    )

    return [
        OperationalReportResponse.model_validate(report)
        for report in reports
    ]


@router.get(
    "/{report_id}",
    response_model=OperationalReportResponse,
    status_code=status.HTTP_200_OK,
)
def get_accessible_operational_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.VIEW_OPERATIONAL_REPORT)
    ),
) -> OperationalReportResponse:
    """Retrieve a report only when the authenticated officer has active access."""

    report = get_accessible_report(
        db=db,
        report_id=report_id,
        officer_account_id=current_user.account_id,
    )

    return OperationalReportResponse.model_validate(report)


@router.post(
    "/{report_id}/station-assignment",
    response_model=ReportStationAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def assign_operational_report_station(
    report_id: int,
    assignment_data: ReportStationAssignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles("SUPERVISOR")),
) -> ReportStationAssignmentResponse:
    """
    Assign an operational report to a station as an authorised supervisor.

    The report's current station, assignment history, and audit event
    are updated in one transaction.
    """

    assignment = assign_report_to_station(
        db=db,
        report_id=report_id,
        assignment_data=assignment_data,
        assigned_by_account_id=current_user.account_id,
        request=request,
    )

    return ReportStationAssignmentResponse.model_validate(assignment)


@router.post(
    "/{report_id}/review",
    response_model=OperationalReportResponse,
    status_code=status.HTTP_200_OK,
)
def review_operational_report_endpoint(
    report_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles("SUPERVISOR")),
) -> OperationalReportResponse:
    """
    Start review of a pending operational report as a supervisor.
    """

    report = review_operational_report(
        db=db,
        report_id=report_id,
        reviewed_by_account_id=current_user.account_id,
        request=request,
    )

    return OperationalReportResponse.model_validate(report)



@router.post(
    "/{report_id}/access",
    response_model=ReportAccessResponse,
    status_code=status.HTTP_201_CREATED,
)
def grant_operational_report_access(
    report_id: int,
    grant_data: ReportAccessGrantCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles("SUPERVISOR")),
) -> ReportAccessResponse:
    """Grant a same-station officer access to an operational report."""

    access = grant_report_access(
        db=db,
        report_id=report_id,
        grant_data=grant_data,
        granted_by_account_id=current_user.account_id,
        request=request,
    )

    return ReportAccessResponse.model_validate(access)


@router.delete(
    "/{report_id}/access/{officer_account_id}",
    response_model=ReportAccessResponse,
    status_code=status.HTTP_200_OK,
)
def revoke_operational_report_access(
    report_id: int,
    officer_account_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_roles("SUPERVISOR")),
) -> ReportAccessResponse:
    """Revoke an officer's active report access while preserving history."""

    access = revoke_report_access(
        db=db,
        report_id=report_id,
        officer_account_id=officer_account_id,
        revoked_by_account_id=current_user.account_id,
        request=request,
    )

    return ReportAccessResponse.model_validate(access)
