"""
設定管理モジュール
環境変数とアプリケーション設定の管理
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    """アプリケーション設定"""

    # アプリケーション基本設定
    APP_NAME: str = "Job Matching System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # サーバー設定
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_HOSTS: List[str] = ["*"]

    # データベース設定
    DATABASE_URL: str = "postgresql://user:password@localhost/jobmatching"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 30

    # Supabase設定
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    SUPABASE_SERVICE_KEY: Optional[str] = None

    # 認証設定
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Redis設定（将来的なキャッシュ用）
    REDIS_URL: Optional[str] = None

    # バッチ処理設定
    BATCH_TIMEZONE: str = "Asia/Tokyo"
    BATCH_MAX_WORKERS: int = 4

    # メール設定
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True

    # GPT-5 nano設定
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-5-nano"
    OPENAI_MAX_TOKENS: int = 100
    OPENAI_TEMPERATURE: float = 0.7

    # ログ設定
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # セキュリティ設定
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # レート制限設定
    RATE_LIMIT_PER_MINUTE: int = 100
    RATE_LIMIT_BURST: int = 200

    # ファイルアップロード設定
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    UPLOAD_DIR: str = "/tmp/uploads"

    # パフォーマンス設定
    PAGE_SIZE_DEFAULT: int = 20
    PAGE_SIZE_MAX: int = 100

    # 監視設定
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090

    class Config:
        env_file = ".env"
        case_sensitive = True

# グローバル設定インスタンス
settings = Settings()

# 環境別設定の検証
def validate_config():
    """設定の検証"""
    errors = []

    if not settings.SECRET_KEY or settings.SECRET_KEY == "your-secret-key-change-in-production":
        errors.append("SECRET_KEY must be set and changed from default")

    if not settings.DATABASE_URL:
        errors.append("DATABASE_URL must be set")

    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        errors.append("Supabase credentials must be set")

    if errors:
        raise ValueError(f"Configuration errors: {', '.join(errors)}")

# 開発環境用のデフォルト設定
def get_development_settings() -> Settings:
    """開発環境用設定"""
    dev_settings = Settings()
    dev_settings.DEBUG = True
    dev_settings.LOG_LEVEL = "DEBUG"
    dev_settings.CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
    return dev_settings

# 本番環境用設定
def get_production_settings() -> Settings:
    """本番環境用設定"""
    prod_settings = Settings()
    prod_settings.DEBUG = False
    prod_settings.LOG_LEVEL = "INFO"
    return prod_settings