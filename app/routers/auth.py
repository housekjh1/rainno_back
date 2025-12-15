"""인증 API"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, RefreshToken, AccountStatus
from app.schemas import *
from app.auth import JWT, Password, Email, get_current_user
from datetime import datetime

router = APIRouter(prefix="/api/auth", tags=["인증"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(dto: RegisterRequest, db: Session = Depends(get_db)):
    """회원가입"""
    # 중복 체크
    if db.query(User).filter(User.username == dto.username).first():
        raise HTTPException(400, "이미 존재하는 사용자명")
    if db.query(User).filter(User.email == dto.email).first():
        raise HTTPException(400, "이미 존재하는 이메일")
    
    # 사용자 생성
    user = User(
        username=dto.username,
        name=dto.name,
        email=dto.email,
        password=Password.hash(dto.password),
        position=dto.position,
        job_title=dto.job_title,
        department=dto.department
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # 인증 이메일 발송
    token = JWT.create_email_token(user.id, user.email, "email_verification", 24)
    Email.send_verification(user.email, user.username, token)
    
    return user


@router.post("/verify-email")
def verify_email(token: str, db: Session = Depends(get_db)):
    """이메일 인증"""
    try:
        payload = JWT.verify_token(token, "email_verification")
        user = db.query(User).filter(User.id == payload["userId"]).first()
        if not user:
            raise HTTPException(404, "사용자 없음")
        
        user.email_verified = 'Y'
        user.status = AccountStatus.ACTIVE
        db.commit()
        return {"message": "이메일 인증 완료"}
    except Exception as e:
        raise HTTPException(400, f"인증 실패: {str(e)}")


@router.post("/login", response_model=TokenResponse)
def login(dto: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """로그인 (1기기 정책)"""
    # 사용자 조회
    user = db.query(User).filter(
        (User.username == dto.login) | (User.email == dto.login)
    ).first()
    
    if not user or not Password.verify(dto.password, user.password):
        raise HTTPException(401, "인증 실패")
    
    if user.status != AccountStatus.ACTIVE:
        raise HTTPException(401, f"계정 상태: {user.status.value}")
    
    if user.email_verified != 'Y':
        raise HTTPException(401, "이메일 인증 필요")
    
    # 기존 토큰 무효화 (1기기 정책)
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id,
        RefreshToken.is_revoked == False
    ).update({"is_revoked": True})
    
    # 새 토큰 생성
    access_token = JWT.create_access_token(user.id, user.email, user.role.value)
    refresh_token = JWT.create_refresh_token(user.id)
    
    # Refresh Token 저장
    rt = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        device_info=request.headers.get("User-Agent"),
        ip_address=request.client.host if request.client else None,
        expires_at=JWT.get_refresh_expire_date()
    )
    db.add(rt)
    
    # 마지막 로그인 업데이트
    user.last_login_at = datetime.utcnow()
    db.commit()
    
    return {"access_token": access_token, "refresh_token": refresh_token}


@router.post("/refresh", response_model=TokenResponse)
def refresh(refresh_token: str, db: Session = Depends(get_db)):
    """토큰 갱신"""
    try:
        payload = JWT.verify_token(refresh_token, "refresh")
        
        # DB에서 토큰 조회
        rt = db.query(RefreshToken).filter(
            RefreshToken.token == refresh_token,
            RefreshToken.is_revoked == False,
            RefreshToken.expires_at > datetime.utcnow()
        ).first()
        
        if not rt:
            raise HTTPException(401, "유효하지 않은 Refresh Token")
        
        # 사용자 조회
        user = db.query(User).filter(User.id == payload["userId"]).first()
        if not user:
            raise HTTPException(404, "사용자 없음")
        
        # 기존 토큰 무효화
        rt.is_revoked = True
        
        # 새 토큰 생성
        new_access = JWT.create_access_token(user.id, user.email, user.role.value)
        new_refresh = JWT.create_refresh_token(user.id)
        
        # 새 Refresh Token 저장
        new_rt = RefreshToken(
            user_id=user.id,
            token=new_refresh,
            device_info=rt.device_info,
            ip_address=rt.ip_address,
            expires_at=JWT.get_refresh_expire_date()
        )
        db.add(new_rt)
        db.commit()
        
        return {"access_token": new_access, "refresh_token": new_refresh}
    except Exception as e:
        raise HTTPException(401, f"토큰 갱신 실패: {str(e)}")


@router.post("/logout")
def logout(refresh_token: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """로그아웃"""
    db.query(RefreshToken).filter(RefreshToken.token == refresh_token).update({"is_revoked": True})
    db.commit()
    return {"message": "로그아웃 성공"}


@router.get("/profile", response_model=UserResponse)
def get_profile(db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """프로필 조회"""
    user = db.query(User).filter(User.id == current_user["userId"]).first()
    if not user:
        raise HTTPException(404, "사용자 없음")
    return user


@router.patch("/profile", response_model=UserResponse)
def update_profile(dto: UpdateProfileRequest, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """프로필 수정"""
    user = db.query(User).filter(User.id == current_user["userId"]).first()
    if not user:
        raise HTTPException(404, "사용자 없음")
    
    if dto.name: user.name = dto.name
    if dto.position: user.position = dto.position
    if dto.job_title: user.job_title = dto.job_title
    if dto.department: user.department = dto.department
    
    db.commit()
    db.refresh(user)
    return user


@router.post("/change-password")
def change_password(dto: ChangePasswordRequest, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """비밀번호 변경"""
    user = db.query(User).filter(User.id == current_user["userId"]).first()
    if not user or not Password.verify(dto.current_password, user.password):
        raise HTTPException(401, "현재 비밀번호가 틀림")
    
    user.password = Password.hash(dto.new_password)
    db.commit()
    return {"message": "비밀번호 변경 완료"}


@router.post("/request-password-reset")
def request_password_reset(email: str, db: Session = Depends(get_db)):
    """비밀번호 재설정 요청"""
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(404, "사용자 없음")
    
    token = JWT.create_email_token(user.id, user.email, "password_reset", 1)
    Email.send_password_reset(user.email, user.username, token)
    return {"message": "재설정 이메일 발송"}


@router.post("/reset-password")
def reset_password(token: str, new_password: str, db: Session = Depends(get_db)):
    """비밀번호 재설정"""
    try:
        payload = JWT.verify_token(token, "password_reset")
        user = db.query(User).filter(User.id == payload["userId"]).first()
        if not user:
            raise HTTPException(404, "사용자 없음")
        
        user.password = Password.hash(new_password)
        db.commit()
        return {"message": "비밀번호 재설정 완료"}
    except Exception as e:
        raise HTTPException(400, f"재설정 실패: {str(e)}")


@router.delete("/account")
def delete_account(db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    """회원 탈퇴 (Soft Delete)"""
    user = db.query(User).filter(User.id == current_user["userId"]).first()
    user.status = AccountStatus.DELETED
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"is_revoked": True})
    db.commit()
    return {"message": "탈퇴 완료"}