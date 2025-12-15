"""FastAPI 메인"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import init_db
from app.routers import auth, member, manager, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """시작/종료 이벤트"""
    init_db()
    print("✅ 서버 시작\n")
    yield
    print("\n🛑 서버 종료")


app = FastAPI(
    title="인증 시스템 API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(auth.router)
app.include_router(member.router)
app.include_router(manager.router)
app.include_router(admin.router)


@app.get("/")
def health():
    return {"status": "ok"}