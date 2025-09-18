"""
データベース接続管理モジュール
SQLAlchemy設定とSupabase接続管理
"""

from sqlalchemy import create_engine, MetaData
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from supabase import create_client, Client
import asyncio
from typing import Generator, Optional
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# SQLAlchemy設定
engine = create_engine(
    settings.DATABASE_URL,
    poolclass=QueuePool,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_pre_ping=True,
    echo=settings.DEBUG
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# モデルのインポート（テーブル作成時に必要）
from app.models import Base

# Supabaseクライアント
supabase_client: Optional[Client] = None

def get_supabase_client() -> Client:
    """Supabaseクライアントを取得"""
    global supabase_client

    if supabase_client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            raise ValueError("Supabase credentials are not configured")

        supabase_client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY
        )
        logger.info("Supabase client initialized")

    return supabase_client

def get_db() -> Generator[Session, None, None]:
    """データベースセッション依存性注入"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

async def get_async_db():
    """非同期データベースセッション"""
    from app.core.async_manager import get_async_manager

    try:
        async_manager = get_async_manager()
        async with async_manager.database_manager.get_session() as session:
            yield session
    except RuntimeError:
        # 非同期マネージャーが初期化されていない場合はスキップ
        logger.warning("非同期マネージャーが初期化されていません")
        yield None

def create_tables():
    """データベーステーブル作成"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("All database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create tables: {e}")
        raise

def drop_tables():
    """データベーステーブル削除（テスト用）"""
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("All database tables dropped successfully")
    except Exception as e:
        logger.error(f"Failed to drop tables: {e}")
        raise

class DatabaseManager:
    """データベース管理クラス"""

    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal

    def get_session(self) -> Session:
        """新しいセッションを取得"""
        return self.SessionLocal()

    def test_connection(self) -> bool:
        """データベース接続テスト"""
        try:
            with self.engine.connect() as conn:
                conn.execute("SELECT 1")
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False

    def execute_raw_sql(self, sql: str, params: dict = None):
        """生SQLの実行"""
        with self.engine.connect() as conn:
            return conn.execute(sql, params or {})

    def get_table_info(self, table_name: str):
        """テーブル情報の取得"""
        metadata = MetaData()
        metadata.reflect(bind=self.engine)

        if table_name in metadata.tables:
            return metadata.tables[table_name]
        else:
            raise ValueError(f"Table {table_name} not found")

# グローバルデータベースマネージャー
db_manager = DatabaseManager()

# データベース初期化関数
async def init_database():
    """データベース初期化"""
    try:
        # 接続テスト
        if not db_manager.test_connection():
            raise Exception("Database connection failed")

        # テーブル作成
        create_tables()

        # Supabaseクライアント初期化
        get_supabase_client()

        logger.info("Database initialization completed successfully")

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise

# データベースクリーンアップ関数
async def cleanup_database():
    """データベースクリーンアップ"""
    try:
        # 接続プールクリーンアップ
        engine.dispose()
        logger.info("Database cleanup completed")
    except Exception as e:
        logger.error(f"Database cleanup failed: {e}")

# トランザクション管理用コンテキストマネージャー
class DatabaseTransaction:
    """データベーストランザクション管理"""

    def __init__(self, db: Session):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.db.rollback()
        else:
            self.db.commit()
        self.db.close()

def get_transaction() -> DatabaseTransaction:
    """トランザクションコンテキストマネージャーを取得"""
    db = SessionLocal()
    return DatabaseTransaction(db)