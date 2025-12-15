"""DTO (요청/응답)"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime
from app.models import Role, AccountStatus


# ========== 요청 DTO ==========
class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=4, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=50)
    position: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None


class LoginRequest(BaseModel):
    login: str
    password: str


class UpdateProfileRequest(BaseModel):
    name: Optional[str] = None
    position: Optional[str] = None
    job_title: Optional[str] = None
    department: Optional[str] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=50)


class UpdateUserStatusRequest(BaseModel):
    user_id: str
    status: AccountStatus


class UpdateUserRoleRequest(BaseModel):
    user_id: str
    role: Role


# ========== 응답 DTO ==========
class UserResponse(BaseModel):
    id: str
    username: str
    name: str
    email: str
    email_verified: str
    position: Optional[str]
    job_title: Optional[str]
    department: Optional[str]
    role: Role
    status: AccountStatus
    created_at: datetime
    last_login_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"