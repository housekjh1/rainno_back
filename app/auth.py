"""인증 유틸리티 (JWT, 비밀번호, 이메일)"""
from jose import jwt, JWTError
from datetime import datetime, timedelta
import bcrypt
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

# 환경 변수
SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"


# ========== JWT ==========
class JWT:
    @staticmethod
    def create_access_token(user_id: str, email: str, role: str) -> str:
        """Access Token 생성"""
        expire = datetime.utcnow() + timedelta(hours=int(os.getenv("ACCESS_TOKEN_HOURS", 1)))
        payload = {"userId": user_id, "email": email, "role": role, "type": "access", "exp": expire}
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def create_refresh_token(user_id: str) -> str:
        """Refresh Token 생성"""
        expire = datetime.utcnow() + timedelta(days=int(os.getenv("REFRESH_TOKEN_DAYS", 30)))
        payload = {"userId": user_id, "type": "refresh", "exp": expire}
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def verify_token(token: str, token_type: str) -> dict:
        """토큰 검증"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            if payload.get("type") != token_type:
                raise JWTError("잘못된 토큰 타입")
            return payload
        except JWTError as e:
            raise JWTError(f"토큰 검증 실패: {str(e)}")
    
    @staticmethod
    def create_email_token(user_id: str, email: str, token_type: str, hours: int = 24) -> str:
        """이메일 토큰 생성 (인증/재설정)"""
        expire = datetime.utcnow() + timedelta(hours=hours)
        payload = {"userId": user_id, "email": email, "type": token_type, "exp": expire}
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    
    @staticmethod
    def get_refresh_expire_date() -> datetime:
        """Refresh Token 만료 일시"""
        return datetime.utcnow() + timedelta(days=int(os.getenv("REFRESH_TOKEN_DAYS", 30)))


# ========== 비밀번호 ==========
class Password:
    @staticmethod
    def hash(password: str) -> str:
        """비밀번호 해싱"""
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12)).decode('utf-8')
    
    @staticmethod
    def verify(plain: str, hashed: str) -> bool:
        """비밀번호 검증"""
        return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))


# ========== 이메일 ==========
class Email:
    @staticmethod
    def send(to: str, subject: str, body: str) -> bool:
        """이메일 발송"""
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = f"{os.getenv('SMTP_FROM')} <{os.getenv('SMTP_USER')}>"
            msg["To"] = to
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "html", "utf-8"))
            
            server = smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT")))
            server.starttls()
            server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            print(f"❌ 이메일 발송 실패: {e}")
            return False
    
    @staticmethod
    def send_verification(email: str, username: str, token: str) -> bool:
        """이메일 인증 메일"""
        link = f"{os.getenv('FRONTEND_URL')}/verify-email?token={token}"
        body = f"""
        <h2>🎉 회원가입을 환영합니다!</h2>
        <p>안녕하세요, <strong>{username}</strong>님!</p>
        <p><a href="{link}">여기를 클릭</a>하여 이메일 인증을 완료해주세요.</p>
        <p style="color: #999;">링크: {link}</p>
        """
        return Email.send(email, "✨ 이메일 인증", body)
    
    @staticmethod
    def send_password_reset(email: str, username: str, token: str) -> bool:
        """비밀번호 재설정 메일"""
        link = f"{os.getenv('FRONTEND_URL')}/reset-password?token={token}"
        body = f"""
        <h2>🔐 비밀번호 재설정</h2>
        <p>안녕하세요, <strong>{username}</strong>님!</p>
        <p><a href="{link}">여기를 클릭</a>하여 비밀번호를 재설정하세요.</p>
        <p style="color: #999;">링크: {link}</p>
        """
        return Email.send(email, "🔐 비밀번호 재설정", body)


# ========== 미들웨어 ==========
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """현재 사용자 (의존성 주입)"""
    try:
        return JWT.verify_token(creds.credentials, "access")
    except JWTError as e:
        raise HTTPException(401, f"인증 실패: {str(e)}")


def require_role(*roles: str):
    """권한 확인 데코레이터"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            user = kwargs.get("current_user")
            if not user or user.get("role") not in roles:
                raise HTTPException(403, f"권한 부족. 필요: {', '.join(roles)}")
            return await func(*args, **kwargs)
        return wrapper
    return decorator