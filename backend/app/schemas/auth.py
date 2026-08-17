"""Authentication & user schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    role_code: str = Field(default="analyst", pattern="^(admin|knowledge_manager|analyst|ai_engineer)$")
    department: str = ""
    title: str = ""


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Optional[dict] = None


class RefreshRequest(BaseModel):
    refresh_token: str


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    role_code: str = "analyst"
    department: str = ""
    title: str = ""


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    department: Optional[str] = None
    title: Optional[str] = None
    avatar_color: Optional[str] = None
    is_active: Optional[bool] = None
    role_code: Optional[str] = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class RoleCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str
    description: str = ""
    permission_codes: List[str] = []


class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permission_codes: Optional[List[str]] = None
