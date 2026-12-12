# backend/app/api/auth.py

"""IPOS Authentication API."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.db.dependencies import get_db
from backend.app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    CurrentUserResponse,
)
from backend.app.schemas.password_change import PasswordChangeRequest
from backend.app.core.dependencies import (
    AuthenticatedUser,
    get_current_user_for_password_change,
)
from backend.app.services.auth_service import (
    authenticate_user,
    AuthenticationError,
)
from backend.app.services.password_service import change_password


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:

    try:
        access_token, must_change_password = authenticate_user(
            db=db,
            email=login_data.email,
            password=login_data.password.get_secret_value(),
        )

    except AuthenticationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        must_change_password=must_change_password,
    )


@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
)
def change_account_password(
    password_data: PasswordChangeRequest,
    request: Request,
    user: AuthenticatedUser = Depends(
        get_current_user_for_password_change
    ),
    db: Session = Depends(get_db),
) -> dict:

    return change_password(
        db=db,
        account_id=user.account_id,
        current_password=password_data.current_password.get_secret_value(),
        new_password=password_data.new_password.get_secret_value(),
        request=request,
    )


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    status_code=status.HTTP_200_OK,
)
def current_user(
    user: AuthenticatedUser = Depends(
        get_current_user_for_password_change
    ),
) -> CurrentUserResponse:

    return CurrentUserResponse(
        account_id=user.account_id,
        person_id=user.person_id,
        email=user.email,
        role=user.role_name,
    )
