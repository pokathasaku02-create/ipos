# backend/app/schemas/officer_account.py
"""
Validated request and response schemas for administrator-created
IPOS officer accounts.
"""

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.app.schemas.auth import EmailAddress


OfficerFirstName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]

OfficerLastName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]

OfficerNationalId = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]

OfficerPlaceOfStay = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]

OfficerPhone = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=20),
]

OfficerServiceNumber = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]

OfficerRank = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]

OfficerSpecialisation = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=50),
]


class OfficerAccountCreate(BaseModel):
    """Fields accepted when an administrator creates an officer account."""

    model_config = ConfigDict(extra="forbid")

    first_name: OfficerFirstName
    last_name: OfficerLastName

    national_id: OfficerNationalId | None = None
    date_of_birth: date | None = None
    place_of_stay: OfficerPlaceOfStay | None = None
    phone: OfficerPhone | None = None

    email: EmailAddress

    station_id: int = Field(
        gt=0,
        description="ID of an existing police station.",
    )

    service_number: OfficerServiceNumber
    officer_rank: OfficerRank

    specialisation: OfficerSpecialisation = "GENERAL"


class OfficerAccountCreateResponse(BaseModel):
    """Officer account details returned after successful creation."""

    model_config = ConfigDict(extra="forbid")

    account_id: int
    person_id: int
    officer_id: int

    first_name: str
    last_name: str
    email: EmailAddress

    station_id: int
    service_number: str
    officer_rank: str
    specialisation: str
    duty_status: str

    initial_password: str = Field(
        description=(
            "Generated initial password. Display once and do not store "
            "in application logs or audit records."
        ),
    )
