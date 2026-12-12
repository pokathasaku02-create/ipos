# backend/app/schemas/password_change.py

"""
IPOS Password Change Schemas.

Defines validated input for authenticated password changes.
"""

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class PasswordChangeRequest(BaseModel):
    """Validate the current and replacement passwords."""

    model_config = ConfigDict(extra="forbid")

    current_password: SecretStr = Field(
        min_length=1,
        max_length=128,
        description="The account's current password.",
    )

    new_password: SecretStr = Field(
        min_length=12,
        max_length=128,
        description=(
            "New password: minimum 12 characters. "
            "Uppercase, lowercase, digits, symbols and spaces are permitted."
        ),
    )
