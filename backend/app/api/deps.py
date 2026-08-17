"""API dependencies: authentication & authorization guards."""

import time
from collections import defaultdict, deque
from typing import Callable, Optional

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import PermissionDeniedError, RateLimitError, UnauthorizedError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repo import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)

# In-memory sliding window rate limiter (per user + route)
_rate_buckets: dict = defaultdict(lambda: deque())


def _check_rate_limit(key: str, limit: int, window: float = 60.0) -> None:
    now = time.monotonic()
    bucket = _rate_buckets[key]
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= limit:
        raise RateLimitError("Rate limit exceeded. Please slow down.")
    bucket.append(now)


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Not authenticated. Please log in.")
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise UnauthorizedError("Invalid token type")
        user_id = int(payload["sub"])
    except Exception:
        raise UnauthorizedError("Invalid or expired token")

    user = UserRepository(db).get(user_id)
    if user is None:
        raise UnauthorizedError("User not found")
    if not user.is_active:
        raise PermissionDeniedError("Account deactivated")

    if settings.RATE_LIMIT_ENABLED:
        key = f"user:{user_id}:{request.url.path}"
        _check_rate_limit(key, settings.RATE_LIMIT_PER_MINUTE)
    return user


def require_permission(code: str) -> Callable:
    """Factory for permission-guarded dependencies."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not user.has_permission(code):
            raise PermissionDeniedError(
                f"Permission '{code}' required. Your role ({user.role.code if user.role else '?'}) does not grant it."
            )
        return user

    return dependency


def require_roles(*codes: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role and user.role.code in codes:
            return user
        raise PermissionDeniedError("Insufficient role for this operation")

    return dependency


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if credentials is None:
        return None
    try:
        payload = decode_token(credentials.credentials)
        user = UserRepository(db).get(int(payload["sub"]))
        return user if user and user.is_active else None
    except Exception:
        return None
