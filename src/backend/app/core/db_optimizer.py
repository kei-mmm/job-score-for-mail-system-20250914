"""
データベース接続最適化システム
高負荷処理での効率的なDB接続管理とクエリ最適化

実装機能:
- 接続プール最適化
- クエリキャッシュ
- バッチクエリ最適化
- デッドロック検出と回避
"""

import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Lock, local
from typing import Any, Dict, List, Optional, TypeVar, Iterator, Callable
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import QueuePool, StaticPool
from sqlalchemy.exc import OperationalError, DisconnectionError
import threading

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass(frozen=True)
class DBMetrics:
    """データベースメトリクス"""

    active_connections: int
    total_connections: int
    idle_connections: int
    query_count: int
    avg_query_time: float
    deadlock_count: int
    cache_hit_rate: float


@dataclass(frozen=True)
class ConnectionPoolConfig:
    """接続プール設定"""

    pool_size: int = 20
    max_overflow: int = 30
    pool_timeout: int = 30
    pool_recycle: int = 3600
    pool_pre_ping: bool = True
    echo: bool = False


class QueryCache:
    """クエリキャッシュシステム"""

    def __init__(self, max_size: int = 1000, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Any] = {}
        self._timestamps: Dict[str, float] = {}
        self._lock = Lock()
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[Any]:
        """キャッシュから値を取得"""
        with self._lock:
            current_time = time.time()

            # TTL チェック
            if key in self._timestamps:
                if current_time - self._timestamps[key] > self.ttl_seconds:
                    self._evict(key)
                    self._misses += 1
                    return None

            if key in self._cache:
                self._hits += 1
                return self._cache[key]

            self._misses += 1
            return None

    def set(self, key: str, value: Any) -> None:
        """キャッシュに値を設定"""
        with self._lock:
            current_time = time.time()

            # サイズ制限チェック
            if len(self._cache) >= self.max_size:
                self._evict_oldest()

            self._cache[key] = value
            self._timestamps[key] = current_time

    def _evict(self, key: str) -> None:
        """指定キーを削除"""
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def _evict_oldest(self) -> None:
        """最古のエントリを削除"""
        if not self._timestamps:
            return

        oldest_key = min(self._timestamps.keys(), key=lambda k: self._timestamps[k])
        self._evict(oldest_key)

    def get_hit_rate(self) -> float:
        """キャッシュヒット率を取得"""
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0

    def clear(self) -> None:
        """キャッシュをクリア"""
        with self._lock:
            self._cache.clear()
            self._timestamps.clear()
            self._hits = 0
            self._misses = 0


class DatabaseOptimizer:
    """データベース最適化管理クラス"""

    def __init__(self, database_url: str, config: Optional[ConnectionPoolConfig] = None):
        self.database_url = database_url
        self.config = config or ConnectionPoolConfig()
        self.query_cache = QueryCache()

        # メトリクス
        self._query_count = 0
        self._total_query_time = 0.0
        self._deadlock_count = 0
        self._lock = Lock()

        # エンジン作成
        self.engine = self._create_optimized_engine()
        self.SessionLocal = sessionmaker(bind=self.engine)

        # スレッドローカルストレージ
        self._local = local()

        logger.info(f"データベース最適化システム初期化: pool_size={self.config.pool_size}")

    def _create_optimized_engine(self) -> Engine:
        """最適化されたエンジンを作成"""
        engine = create_engine(
            self.database_url,
            poolclass=QueuePool,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            pool_timeout=self.config.pool_timeout,
            pool_recycle=self.config.pool_recycle,
            pool_pre_ping=self.config.pool_pre_ping,
            echo=self.config.echo,
            connect_args={
                "connect_timeout": 10,
                "application_name": "job_matching_system",
            }
        )

        # イベントハンドラー設定
        event.listen(engine, "before_cursor_execute", self._before_query)
        event.listen(engine, "after_cursor_execute", self._after_query)

        return engine

    def _before_query(self, conn, cursor, statement, parameters, context, executemany):
        """クエリ実行前処理"""
        context._query_start_time = time.time()

    def _after_query(self, conn, cursor, statement, parameters, context, executemany):
        """クエリ実行後処理"""
        if hasattr(context, '_query_start_time'):
            query_time = time.time() - context._query_start_time

            with self._lock:
                self._query_count += 1
                self._total_query_time += query_time

            # 遅いクエリのログ
            if query_time > 1.0:  # 1秒以上
                logger.warning(f"遅いクエリ検出: {query_time:.3f}秒, SQL: {statement[:100]}...")

    @contextmanager
    def get_session(self) -> Iterator[Session]:
        """セッションコンテキストマネージャー"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"データベースエラー: {e}")
            raise
        finally:
            session.close()

    @contextmanager
    def get_thread_local_session(self) -> Iterator[Session]:
        """スレッドローカルセッション取得"""
        if not hasattr(self._local, 'session') or self._local.session is None:
            self._local.session = self.SessionLocal()

        session = self._local.session
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"スレッドローカルセッションエラー: {e}")
            raise
        finally:
            # スレッドローカルセッションは明示的に閉じない
            pass

    def execute_with_cache(self, query: str, params: Optional[Dict] = None, ttl: int = 300) -> Any:
        """キャッシュ付きクエリ実行"""
        # キャッシュキー生成
        cache_key = f"{query}:{params}"

        # キャッシュチェック
        cached_result = self.query_cache.get(cache_key)
        if cached_result is not None:
            logger.debug(f"クエリキャッシュヒット: {query[:50]}...")
            return cached_result

        # クエリ実行
        with self.get_session() as session:
            result = session.execute(text(query), params or {}).fetchall()

        # キャッシュに保存
        self.query_cache.set(cache_key, result)
        logger.debug(f"クエリ結果をキャッシュ: {query[:50]}...")

        return result

    def execute_batch_query(self, queries: List[str], params_list: List[Dict] = None) -> List[Any]:
        """バッチクエリ実行"""
        if params_list is None:
            params_list = [{}] * len(queries)

        results = []

        with self.get_session() as session:
            try:
                # トランザクション内でバッチ実行
                for query, params in zip(queries, params_list):
                    result = session.execute(text(query), params).fetchall()
                    results.append(result)

                logger.info(f"バッチクエリ実行完了: {len(queries)}件")

            except OperationalError as e:
                if "deadlock" in str(e).lower():
                    with self._lock:
                        self._deadlock_count += 1
                    logger.warning(f"デッドロック検出: {e}")
                    raise
                else:
                    raise

        return results

    def execute_chunked_operation(
        self,
        data: List[T],
        operation: Callable[[List[T], Session], Any],
        chunk_size: int = 1000
    ) -> List[Any]:
        """チャンク単位での操作実行"""
        results = []

        for i in range(0, len(data), chunk_size):
            chunk = data[i:i + chunk_size]

            with self.get_session() as session:
                try:
                    result = operation(chunk, session)
                    results.append(result)

                    logger.debug(f"チャンク処理完了: {i//chunk_size + 1}/{(len(data) + chunk_size - 1)//chunk_size}")

                except Exception as e:
                    logger.error(f"チャンク処理エラー: chunk {i//chunk_size + 1}, error: {e}")
                    raise

        return results

    def get_db_metrics(self) -> DBMetrics:
        """データベースメトリクス取得"""
        pool = self.engine.pool

        with self._lock:
            avg_query_time = (
                self._total_query_time / self._query_count
                if self._query_count > 0
                else 0.0
            )

        return DBMetrics(
            active_connections=pool.checkedout(),
            total_connections=pool.size(),
            idle_connections=pool.checkedin(),
            query_count=self._query_count,
            avg_query_time=avg_query_time,
            deadlock_count=self._deadlock_count,
            cache_hit_rate=self.query_cache.get_hit_rate()
        )

    def health_check(self) -> bool:
        """データベースヘルスチェック"""
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1")).fetchone()
                return True
        except Exception as e:
            logger.error(f"データベースヘルスチェック失敗: {e}")
            return False

    def optimize_connection_pool(self) -> None:
        """接続プール最適化"""
        metrics = self.get_db_metrics()

        logger.info(f"接続プール状況: active={metrics.active_connections}, total={metrics.total_connections}")

        # 接続プール使用率が高い場合の警告
        if metrics.active_connections / metrics.total_connections > 0.8:
            logger.warning("接続プール使用率が高水準です。pool_sizeの増加を検討してください。")

        # 遅いクエリが多い場合の警告
        if metrics.avg_query_time > 0.5:
            logger.warning(f"平均クエリ時間が遅いです: {metrics.avg_query_time:.3f}秒")

        # デッドロックが多い場合の警告
        if metrics.deadlock_count > 10:
            logger.warning(f"デッドロック発生が多いです: {metrics.deadlock_count}回")

    def close(self) -> None:
        """リソースクリーンアップ"""
        self.engine.dispose()
        self.query_cache.clear()
        logger.info("データベース最適化システム終了")


# グローバルオプティマイザーインスタンス
_global_db_optimizer: Optional[DatabaseOptimizer] = None


def get_db_optimizer() -> DatabaseOptimizer:
    """グローバルデータベースオプティマイザー取得"""
    global _global_db_optimizer

    if _global_db_optimizer is None:
        raise RuntimeError("データベースオプティマイザーが初期化されていません")

    return _global_db_optimizer


def configure_db_optimizer(database_url: str, config: Optional[ConnectionPoolConfig] = None) -> None:
    """データベースオプティマイザー設定"""
    global _global_db_optimizer
    _global_db_optimizer = DatabaseOptimizer(database_url, config)


@contextmanager
def optimized_db_session():
    """最適化されたデータベースセッション"""
    optimizer = get_db_optimizer()
    with optimizer.get_session() as session:
        yield session


def execute_optimized_query(query: str, params: Optional[Dict] = None, use_cache: bool = True) -> Any:
    """最適化されたクエリ実行"""
    optimizer = get_db_optimizer()

    if use_cache:
        return optimizer.execute_with_cache(query, params)
    else:
        with optimizer.get_session() as session:
            return session.execute(text(query), params or {}).fetchall()


def get_db_health_status() -> Dict[str, Any]:
    """データベースヘルス状況取得"""
    optimizer = get_db_optimizer()
    metrics = optimizer.get_db_metrics()

    return {
        "healthy": optimizer.health_check(),
        "metrics": {
            "active_connections": metrics.active_connections,
            "total_connections": metrics.total_connections,
            "idle_connections": metrics.idle_connections,
            "query_count": metrics.query_count,
            "avg_query_time": metrics.avg_query_time,
            "deadlock_count": metrics.deadlock_count,
            "cache_hit_rate": metrics.cache_hit_rate,
        }
    }