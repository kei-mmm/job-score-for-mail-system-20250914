"""
FastAPI メインアプリケーション
求人マッチングシステム管理API
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
from typing import Dict, Any
import logging
import uvicorn

from app.api.routers import jobs, users, batches, analytics, system
from app.core.auth import get_current_user_from_token, TokenData
from app.core.database import get_db
from app.core.config import get_settings
from app.middleware.security import (
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    CSRFProtectionMiddleware,
    RequestLoggingMiddleware,
    get_security_middleware_config
)

# 構造化ログ設定
from app.core.logging import configure_logging, get_logger, create_request_context, clear_context

# 監視システム設定
from app.core.monitoring import (
    initialize_monitoring,
    get_application_monitor,
    get_health_checker,
    get_prometheus_metrics,
    get_comprehensive_status,
    shutdown_monitoring,
    record_request_metrics
)

# セキュリティ強化システム設定
from app.core.security import initialize_security_systems

configure_logging("job_matching_api", "INFO")
logger = get_logger(__name__)

# 監視システム初期化
initialize_monitoring(system_interval=30)

# セキュリティ強化システム初期化
initialize_security_systems()

# セキュリティ
security = HTTPBearer()

# 設定
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """アプリケーションライフサイクル管理"""
    # 起動時処理
    logger.info("求人マッチングシステム API 起動",
                service="job_matching_api",
                version="1.0.0",
                event_type="startup")

    yield

    # 終了時処理
    logger.info("求人マッチングシステム API 終了",
                service="job_matching_api",
                event_type="shutdown")
    shutdown_monitoring()


# FastAPIアプリケーション作成
app = FastAPI(
    title="求人マッチングシステム管理API",
    description="日次40万件マッチング処理と1万通メール配信システムの管理API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# セキュリティミドルウェア設定
security_config = get_security_middleware_config()

# セキュリティミドルウェア追加（順序重要）
if security_config["request_logging"]["enabled"]:
    app.add_middleware(RequestLoggingMiddleware)

if security_config["security_headers"]["enabled"]:
    app.add_middleware(SecurityHeadersMiddleware)

if security_config["csrf_protection"]["enabled"]:
    app.add_middleware(CSRFProtectionMiddleware)

if security_config["rate_limit"]["enabled"]:
    app.add_middleware(
        RateLimitMiddleware,
        requests_per_minute=security_config["rate_limit"]["requests_per_minute"]
    )

# CORS設定（セキュリティミドルウェアの後）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS if hasattr(settings, 'ALLOWED_ORIGINS') else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 認証依存性
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> TokenData:
    """JWT認証（セキュリティホール修正完了）"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="認証トークンが必要です",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 真のJWT検証（ハードコードトークン完全削除）
    token_data = get_current_user_from_token(credentials.credentials)
    return token_data


# ヘルスチェック
@app.get("/health", tags=["システム"])
async def health_check():
    """拡張ヘルスチェックエンドポイント"""
    try:
        comprehensive_status = await get_comprehensive_status()
        return comprehensive_status
    except Exception as e:
        logger.error("ヘルスチェック失敗", error=str(e))
        return {
            "status": "unhealthy",
            "service": "job-matching-api",
            "version": "1.0.0",
            "error": str(e),
            "timestamp": "2024-01-01T00:00:00Z"
        }


# Prometheusメトリクス
@app.get("/metrics", tags=["システム"])
async def prometheus_metrics():
    """Prometheusメトリクスエンドポイント"""
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(get_prometheus_metrics(), media_type="text/plain")


# 基本情報
@app.get("/", tags=["システム"])
async def root():
    """APIルート情報"""
    return {
        "service": "求人マッチングシステム管理API",
        "version": "1.0.0",
        "description": "日次40万件マッチング処理システム",
        "features": [
            "求人データ管理",
            "ユーザー管理",
            "バッチ処理制御",
            "分析レポート",
            "システム監視"
        ],
        "docs": "/docs"
    }


# エラーハンドラー
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """HTTPエラーハンドラー"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "path": str(request.url)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """一般例外ハンドラー"""
    logger.error(f"予期しないエラー: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "内部サーバーエラー",
            "status_code": 500,
            "path": str(request.url)
        }
    )


# ルーター登録
app.include_router(
    jobs.router,
    prefix="/api/v1/jobs",
    tags=["求人管理"],
    dependencies=[Depends(get_current_user)]
)

app.include_router(
    users.router,
    prefix="/api/v1/users",
    tags=["ユーザー管理"],
    dependencies=[Depends(get_current_user)]
)

app.include_router(
    batches.router,
    prefix="/api/v1/batches",
    tags=["バッチ処理"],
    dependencies=[Depends(get_current_user)]
)

app.include_router(
    analytics.router,
    prefix="/api/v1/analytics",
    tags=["分析レポート"],
    dependencies=[Depends(get_current_user)]
)

app.include_router(
    system.router,
    prefix="/api/v1/system",
    tags=["システム管理"],
    dependencies=[Depends(get_current_user)]
)


if __name__ == "__main__":
    uvicorn.run(
        "app.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )