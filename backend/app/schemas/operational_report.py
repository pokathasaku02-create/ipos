"""
IPOS Operational Report API Schemas.

Defines validated request and response structures for reports.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


ReportTitle = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
    ),
]

ReportDescription = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]

IncidentLocation = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=255,
    ),
]


class OperationalReportCreate(BaseModel):
    """Fields accepted when an authorised officer registers a report."""

    model_config = ConfigDict(extra="forbid")

    report_title: ReportTitle = Field(
        description="Short title describing the reported incident.",
    )

    description: ReportDescription = Field(
        description="Detailed description of the reported incident.",
    )

    incident_datetime: datetime | None = Field(
        default=None,
        description="Date and time when the incident occurred, if known.",
    )

    incident_location: IncidentLocation | None = Field(
        default=None,
        description="Location where the incident occurred, if known.",
    )


class OperationalReportResponse(BaseModel):
    """Report information returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    report_id: int
    report_reference: str
    source_type: str
    submitted_by_account_id: int
    report_title: str
    description: str
    incident_datetime: datetime | None
    incident_location: str | None
    station_id: int | None
    status: str
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime


class ReportStationAssignmentCreate(BaseModel):
    """Validated request for assigning a report to a police station."""

    model_config = ConfigDict(extra="forbid")

    station_id: int = Field(
        gt=0,
        description="Existing station that will take responsibility for the report.",
    )

    assignment_reason: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
    ] = Field(
        description="Reason for assigning the report to this station.",
    )


class ReportStationAssignmentResponse(BaseModel):
    """Station assignment record returned after a successful assignment."""

    model_config = ConfigDict(from_attributes=True)

    report_station_assignment_id: int
    report_id: int
    station_id: int
    assigned_by_account_id: int
    assigned_at: datetime
    ended_by_account_id: int | None
    ended_at: datetime | None
    assignment_reason: str
