"""서버 실행"""
import os
import uvicorn
from dotenv import load_dotenv

load_dotenv()
PORT = int(os.getenv("PORT", 4000))

if __name__ == "__main__":
    print(f"🚀 서버 시작: http://localhost:{PORT}/docs\n")
    uvicorn.run("app.main:app", host="0.0.0.0", port=PORT, reload=True)