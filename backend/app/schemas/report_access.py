"""Validated request and response schemas for operational report access."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


AccessReason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]


class ReportAccessGrantCreate(BaseModel):
    """Request to grant an officer access to an operational report."""

    model_config = ConfigDict(extra="forbid")

    officer_account_id: int = Field(gt=0)
    reason: AccessReason


class ReportAccessResponse(BaseModel):
    """Report access record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    report_access_id: int
    report_id: int
    officer_account_id: int
    granted_by_account_id: int
    granted_at: datetime
    revoked_by_account_id: int | None
    revoked_at: datetime | None
