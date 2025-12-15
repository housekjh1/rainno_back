"""데이터베이스 모델"""
from sqlalchemy import Column, String, Enum, DateTime, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import enum
import uuid


# ========== Enum 정의 ==========
class Role(str, enum.Enum):
    """권한"""
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    MEMBER = "MEMBER"


class AccountStatus(str, enum.Enum):
    """계정 상태"""
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"
    DELETED = "DELETED"


# ========== User 테이블 ==========
class User(Base):
    """사용자"""
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    email_verified = Column(String(1), default='N', nullable=False)
    password = Column(String(255), nullable=False)
    
    # 조직 정보
    position = Column(String(50), nullable=True)
    job_title = Column(String(100), nullable=True)
    department = Column(String(100), nullable=True)
    
    # 권한 및 상태
    role = Column(Enum(Role), default=Role.MEMBER, nullable=False)
    status = Column(Enum(AccountStatus), default=AccountStatus.PENDING, nullable=False)
    
    # 일시
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationship
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")


# ========== RefreshToken 테이블 ==========
class RefreshToken(Base):
    """리프레시 토큰 (1기기 정책)"""
    __tablename__ = "refresh_tokens"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(500), unique=True, nullable=False, index=True)
    device_info = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationship
    user = relationship("User", back_populates="refresh_tokens")