"""Authentication and User Profile Endpoints for RailOpt AI."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.auth import LoginRequest, Token, UserResponse
from backend.app.services.auth_service import (
    auth_service,
    create_access_token,
    get_current_user,
)
from backend.app.models.user import User
from backend.app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticates railway user and returns HS256 JWT access token."""
    user = auth_service.authenticate_user(payload.username, payload.password, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    role_name = user.role.name if user.role else "CONTROLLER"
    token_data = {
        "sub": user.username,
        "user_id": user.id,
        "role": role_name,
    }
    token = create_access_token(token_data, expires_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return Token(
        access_token=token,
        token_type="bearer",
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Returns profile and role of currently authenticated railway user."""
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role.name if current_user.role else "CONTROLLER",
        is_active=current_user.is_active,
    )
