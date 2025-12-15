# app/routers/manager.py
"""매니저 API"""
from fastapi import APIRouter, Depends
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/api/manager", tags=["매니저"])

@router.get("/dashboard")
@require_role("MANAGER", "ADMIN")
async def dashboard(current_user: dict = Depends(get_current_user)):
    return {"message": "매니저 대시보드", "user": current_user}