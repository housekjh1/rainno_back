# app/routers/admin.py
"""관리자 API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import UserResponse, UpdateUserStatusRequest, UpdateUserRoleRequest
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/api/admin", tags=["관리자"])

@router.get("/dashboard")
@require_role("ADMIN")
async def dashboard(current_user: dict = Depends(get_current_user)):
    return {"message": "관리자 대시보드", "user": current_user}

@router.get("/users")
@require_role("ADMIN")
async def get_users(db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    users = db.query(User).all()
    return users

@router.patch("/users/status")
@require_role("ADMIN")
async def update_status(dto: UpdateUserStatusRequest, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    user = db.query(User).filter(User.id == dto.user_id).first()
    if not user:
        raise HTTPException(404, "사용자 없음")
    user.status = dto.status
    db.commit()
    return {"message": "상태 변경 완료"}

@router.patch("/users/role")
@require_role("ADMIN")
async def update_role(dto: UpdateUserRoleRequest, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    user = db.query(User).filter(User.id == dto.user_id).first()
    if not user:
        raise HTTPException(404, "사용자 없음")
    user.role = dto.role
    db.commit()
    return {"message": "권한 변경 완료"}