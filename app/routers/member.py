# app/routers/member.py
"""회원 API"""
from fastapi import APIRouter, Depends
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/api/member", tags=["회원"])

@router.get("/dashboard")
@require_role("MEMBER", "MANAGER", "ADMIN")
async def dashboard(current_user: dict = Depends(get_current_user)):
    return {"message": "회원 대시보드", "user": current_user}