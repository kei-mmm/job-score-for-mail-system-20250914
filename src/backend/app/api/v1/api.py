"""
API v1 ルーター統合
全エンドポイントのルーターを統合管理
"""

from fastapi import APIRouter

# 将来的にここにルーターを追加
# from app.api.v1.endpoints import auth, users, jobs

api_router = APIRouter()

# 基本的なヘルスチェックエンドポイント
@api_router.get("/ping")
async def ping():
    """Ping エンドポイント"""
    return {"message": "pong"}

# 将来的なルーター追加例
# api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
# api_router.include_router(users.router, prefix="/users", tags=["users"])
# api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])