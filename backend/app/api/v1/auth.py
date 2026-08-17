"""Authentication routes."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.exceptions import PermissionDeniedError
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, PasswordChange, RefreshRequest, RegisterRequest, TokenResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_info(request: Request):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    return ip, ua


@router.post("/register", response_model=TokenResponse)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """Create an account. Open registration can be disabled in production by
    the ADMIN_ALLOW_REGISTRATION setting (enforced in main router setup)."""
    ip, ua = _client_info(request)
    return auth_service.register(
        db, body.email, body.full_name, body.password,
        role_code=body.role_code, department=body.department, title=body.title,
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip, ua = _client_info(request)
    return auth_service.login(db, body.email, body.password, ip=ip, user_agent=ua)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh(db, body.refresh_token)


@router.post("/change-password")
def change_password(body: PasswordChange, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    auth_service.change_password(db, user.id, body.current_password, body.new_password)
    return {"message": "Password updated"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user.to_dict()
