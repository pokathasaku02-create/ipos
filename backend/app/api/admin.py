# backend/app/api/admin.py
"""
IPOS Administrator API.

Provides protected endpoints for system administration.
"""

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from backend.app.core.authorization import require_permissions
from backend.app.core.dependencies import AuthenticatedUser
from backend.app.core.permissions import Permission
from backend.app.db.dependencies import get_db
from backend.app.schemas.officer_account import (
    OfficerAccountCreate,
    OfficerAccountCreateResponse,
)
from backend.app.services.officer_account_service import (
    create_officer_account,
)


router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
)


@router.post(
    "/officers",
    response_model=OfficerAccountCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_officer_account_endpoint(
    officer_data: OfficerAccountCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(
        require_permissions(Permission.CREATE_OFFICER_ACCOUNTS)
    ),
) -> OfficerAccountCreateResponse:
    """
    Create an officer account as an authorised administrator.

    The authenticated administrator's identity is determined by
    the backend, not supplied by the client.
    """

    result = create_officer_account(
        db=db,
        officer_data=officer_data,
        created_by_account_id=current_user.account_id,
        request=request,
    )

    return OfficerAccountCreateResponse.model_validate(result)
