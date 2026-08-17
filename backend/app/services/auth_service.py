"""Authentication & authorization service."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.exceptions import (
    ConflictError, NotFoundError, PermissionDeniedError, UnauthorizedError, ValidationError
)
from app.core.security import (
    create_access_token, create_refresh_token, decode_token, hash_password, verify_password
)
from app.models.user import User
from app.repositories.user_repo import RoleRepository, UserRepository
from app.services.audit_service_proxy import audit


class AuthService:
    def register(self, db, email: str, full_name: str, password: str,
                 role_code: str = "analyst", department: str = "", title: str = "") -> Dict[str, Any]:
        repo = UserRepository(db)
        if repo.get_by_email(email):
            raise ConflictError("An account with this email already exists")
        role_repo = RoleRepository(db)
        role = role_repo.get_by_code(role_code)
        if role is None:
            raise ValidationError(f"Unknown role: {role_code}")
        user = User(
            email=email.lower(),
            full_name=full_name,
            department=department,
            title=title,
            role_id=role.id,
        )
        user.set_password(password)
        db.add(user)
        db.commit()
        audit(db, None, email, "user.register", "user", user.id, {"role": role_code})
        return self._tokens(user)

    def login(self, db, email: str, password: str, ip: str = "", user_agent: str = "") -> Dict[str, Any]:
        repo = UserRepository(db)
        user = repo.get_by_email(email)
        if user is None or not user.check_password(password):
            audit(db, None, email, "auth.login_failed", "user", "", {"reason": "bad_credentials"}, ip=ip, user_agent=user_agent, status="failed")
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise PermissionDeniedError("Account is deactivated. Contact an administrator.")
        user.last_login_at = datetime.utcnow()
        db.commit()
        audit(db, user.id, user.email, "auth.login", "user", user.id, ip=ip, user_agent=user_agent)
        return self._tokens(user)

    def refresh(self, db, refresh_token: str) -> Dict[str, Any]:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise UnauthorizedError("Invalid refresh token")
            user = UserRepository(db).get(int(payload["sub"]))
            if user is None or not user.is_active:
                raise UnauthorizedError("Account unavailable")
            return self._tokens(user)
        except Exception:
            raise UnauthorizedError("Invalid or expired refresh token")

    def _tokens(self, user: User) -> Dict[str, Any]:
        from app.core.config import settings
        return {
            "access_token": create_access_token(str(user.id), {"role": user.role.code if user.role else ""}),
            "refresh_token": create_refresh_token(str(user.id)),
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": user.to_dict(),
        }

    def change_password(self, db, user_id: int, current: str, new: str) -> None:
        user = UserRepository(db).get(user_id)
        if user is None:
            raise NotFoundError("User not found")
        if not user.check_password(current):
            raise ValidationError("Current password is incorrect")
        user.set_password(new)
        db.commit()
        audit(db, user_id, user.email, "user.change_password", "user", user_id)

    def require_permission(self, user: User, code: str) -> None:
        if not user.has_permission(code):
            raise PermissionDeniedError(f"You do not have the '{code}' permission")


auth_service = AuthService()
