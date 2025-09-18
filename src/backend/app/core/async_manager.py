"""
非同期処理管理システム
I/O集約処理の非同期化とタスクキュー実装

実装機能:
- 非同期データベース接続
- 外部API呼び出し非同期化
- タスクキュー実装
- デッドロック対策
"""

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, TypeVar, Awaitable, Union
import aiohttp
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from concurrent.futures import ThreadPoolExecutor
import weakref
from collections import deque
import json

logger = logging.getLogger(__name__)

T = TypeVar("T")


class TaskStatus(Enum):
    """タスクステータス"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class AsyncTaskResult:
    """非同期タスク結果"""
    task_id: str
    status: TaskStatus
    result: Any
    error: Optional[str]
    execution_time: float
    created_at: datetime
    completed_at: Optional[datetime]


@dataclass(frozen=True)
class AsyncMetrics:
    """非同期処理メトリクス"""
    active_tasks: int
    completed_tasks: int
    failed_tasks: int
    avg_execution_time: float
    queue_size: int
    concurrent_connections: int


class AsyncTaskQueue:
    """非同期タスクキュー"""

    def __init__(self, max_concurrent: int = 10, max_queue_size: int = 1000):
        self.max_concurrent = max_concurrent
        self.max_queue_size = max_queue_size
        self._queue: deque = deque()
        self._running_tasks: Dict[str, asyncio.Task] = {}
        self._completed_tasks: Dict[str, AsyncTaskResult] = {}
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._task_counter = 0
        self._lock = asyncio.Lock()

    async def submit_task(
        self,
        coro: Awaitable[T],
        task_id: Optional[str] = None,
        priority: int = 0
    ) -> str:
        """タスクをキューに投入"""
        async with self._lock:
            if len(self._queue) >= self.max_queue_size:
                raise RuntimeError("タスクキューが満杯です")

            if task_id is None:
                self._task_counter += 1
                task_id = f"task_{self._task_counter}_{int(time.time())}"

            task_info = {
                "id": task_id,
                "coro": coro,
                "priority": priority,
                "created_at": datetime.now()
            }

            # 優先度順に挿入
            inserted = False
            for i, existing_task in enumerate(self._queue):
                if priority > existing_task["priority"]:
                    self._queue.insert(i, task_info)
                    inserted = True
                    break

            if not inserted:
                self._queue.append(task_info)

            logger.debug(f"タスク投入: {task_id}, priority={priority}, queue_size={len(self._queue)}")

            # キューの処理を開始
            asyncio.create_task(self._process_queue())

            return task_id

    async def _process_queue(self):
        """キューの処理"""
        while self._queue:
            async with self._lock:
                if not self._queue:
                    break

                if len(self._running_tasks) >= self.max_concurrent:
                    break

                task_info = self._queue.popleft()

            task_id = task_info["id"]
            coro = task_info["coro"]
            created_at = task_info["created_at"]

            # セマフォを使用して同時実行数を制限
            async with self._semaphore:
                task = asyncio.create_task(self._execute_task(task_id, coro, created_at))
                self._running_tasks[task_id] = task

                try:
                    await task
                finally:
                    self._running_tasks.pop(task_id, None)

    async def _execute_task(self, task_id: str, coro: Awaitable[T], created_at: datetime) -> T:
        """タスクの実行"""
        start_time = time.time()

        try:
            logger.debug(f"タスク実行開始: {task_id}")
            result = await coro
            execution_time = time.time() - start_time

            task_result = AsyncTaskResult(
                task_id=task_id,
                status=TaskStatus.COMPLETED,
                result=result,
                error=None,
                execution_time=execution_time,
                created_at=created_at,
                completed_at=datetime.now()
            )

            logger.debug(f"タスク実行完了: {task_id}, time={execution_time:.3f}s")

        except asyncio.CancelledError:
            execution_time = time.time() - start_time
            task_result = AsyncTaskResult(
                task_id=task_id,
                status=TaskStatus.CANCELLED,
                result=None,
                error="タスクがキャンセルされました",
                execution_time=execution_time,
                created_at=created_at,
                completed_at=datetime.now()
            )
            logger.warning(f"タスクキャンセル: {task_id}")

        except Exception as e:
            execution_time = time.time() - start_time
            error_msg = str(e)
            task_result = AsyncTaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                result=None,
                error=error_msg,
                execution_time=execution_time,
                created_at=created_at,
                completed_at=datetime.now()
            )
            logger.error(f"タスク実行失敗: {task_id}, error={error_msg}")

        # 完了したタスクを記録
        async with self._lock:
            self._completed_tasks[task_id] = task_result

        return task_result.result

    async def get_task_result(self, task_id: str) -> Optional[AsyncTaskResult]:
        """タスク結果取得"""
        async with self._lock:
            return self._completed_tasks.get(task_id)

    async def cancel_task(self, task_id: str) -> bool:
        """タスクキャンセル"""
        async with self._lock:
            if task_id in self._running_tasks:
                task = self._running_tasks[task_id]
                task.cancel()
                logger.info(f"タスクキャンセル要求: {task_id}")
                return True
            return False

    def get_metrics(self) -> AsyncMetrics:
        """メトリクス取得"""
        completed_tasks = [t for t in self._completed_tasks.values() if t.status == TaskStatus.COMPLETED]
        failed_tasks = [t for t in self._completed_tasks.values() if t.status == TaskStatus.FAILED]

        avg_execution_time = 0.0
        if completed_tasks:
            avg_execution_time = sum(t.execution_time for t in completed_tasks) / len(completed_tasks)

        return AsyncMetrics(
            active_tasks=len(self._running_tasks),
            completed_tasks=len(completed_tasks),
            failed_tasks=len(failed_tasks),
            avg_execution_time=avg_execution_time,
            queue_size=len(self._queue),
            concurrent_connections=len(self._running_tasks)
        )


class AsyncDatabaseManager:
    """非同期データベース管理"""

    def __init__(self, database_url: str, pool_size: int = 20):
        # SQLiteの場合はファイルURLに変換
        if database_url.startswith("sqlite"):
            # 非同期SQLiteエンジン作成
            if "aiosqlite" not in database_url:
                database_url = database_url.replace("sqlite://", "sqlite+aiosqlite://")

            self.async_engine = create_async_engine(
                database_url,
                pool_pre_ping=True,
                echo=False
            )
        else:
            # PostgreSQL等の場合
            self.async_engine = create_async_engine(
                database_url,
                pool_size=pool_size,
                max_overflow=30,
                pool_pre_ping=True,
                echo=False
            )

        self.AsyncSessionLocal = async_sessionmaker(
            bind=self.async_engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        logger.info(f"非同期データベースマネージャー初期化: pool_size={pool_size}")

    @asynccontextmanager
    async def get_session(self):
        """非同期セッション取得"""
        async with self.AsyncSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                logger.error(f"非同期データベースエラー: {e}")
                raise
            finally:
                await session.close()

    async def execute_query(self, query: str, params: Optional[Dict] = None) -> Any:
        """非同期クエリ実行"""
        from sqlalchemy import text
        async with self.get_session() as session:
            result = await session.execute(text(query), params or {})

            # DDL文等で結果を返さない場合のハンドリング
            try:
                if result.returns_rows:
                    return result.fetchall()
                else:
                    # CREATE, DROP, INSERT等の場合は実行結果のみ
                    return result.rowcount
            except Exception:
                # フォールバック: 結果を返さない操作
                return None

    async def execute_batch_queries(self, queries: List[str], params_list: List[Dict] = None) -> List[Any]:
        """非同期バッチクエリ実行"""
        from sqlalchemy import text
        if params_list is None:
            params_list = [{}] * len(queries)

        results = []
        async with self.get_session() as session:
            for query, params in zip(queries, params_list):
                result = await session.execute(text(query), params)

                try:
                    if result.returns_rows:
                        results.append(result.fetchall())
                    else:
                        results.append(result.rowcount)
                except Exception:
                    results.append(None)

        return results

    async def close(self):
        """接続クリーンアップ"""
        await self.async_engine.dispose()


class AsyncHTTPClient:
    """非同期HTTP クライアント"""

    def __init__(self, timeout: int = 30, max_connections: int = 100):
        connector = aiohttp.TCPConnector(
            limit=max_connections,
            limit_per_host=20,
            ttl_dns_cache=300,
            use_dns_cache=True
        )

        timeout_config = aiohttp.ClientTimeout(total=timeout)

        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout_config,
            headers={"User-Agent": "JobMatchingSystem/1.0"}
        )

        logger.info(f"非同期HTTPクライアント初期化: max_connections={max_connections}")

    async def get(self, url: str, params: Optional[Dict] = None, headers: Optional[Dict] = None) -> Dict[str, Any]:
        """非同期GET リクエスト"""
        try:
            async with self.session.get(url, params=params, headers=headers) as response:
                response.raise_for_status()
                content_type = response.headers.get('content-type', '')

                if 'application/json' in content_type:
                    return await response.json()
                else:
                    text = await response.text()
                    return {"text": text, "status": response.status}

        except aiohttp.ClientError as e:
            logger.error(f"HTTP GET エラー: {url}, error={e}")
            raise

    async def post(self, url: str, data: Optional[Dict] = None, json_data: Optional[Dict] = None,
                   headers: Optional[Dict] = None) -> Dict[str, Any]:
        """非同期POST リクエスト"""
        try:
            kwargs = {}
            if json_data:
                kwargs['json'] = json_data
            elif data:
                kwargs['data'] = data

            async with self.session.post(url, headers=headers, **kwargs) as response:
                response.raise_for_status()
                content_type = response.headers.get('content-type', '')

                if 'application/json' in content_type:
                    return await response.json()
                else:
                    text = await response.text()
                    return {"text": text, "status": response.status}

        except aiohttp.ClientError as e:
            logger.error(f"HTTP POST エラー: {url}, error={e}")
            raise

    async def close(self):
        """セッションクリーンアップ"""
        await self.session.close()


class AsyncManager:
    """非同期処理管理クラス"""

    def __init__(self, database_url: str, max_concurrent_tasks: int = 20):
        self.database_manager = AsyncDatabaseManager(database_url)
        self.http_client = AsyncHTTPClient()
        self.task_queue = AsyncTaskQueue(max_concurrent=max_concurrent_tasks)

        # デッドロック対策用のタイムアウト設定
        self.deadlock_timeout = 30.0

        logger.info(f"非同期マネージャー初期化: max_concurrent={max_concurrent_tasks}")

    async def submit_io_task(self, coro: Awaitable[T], priority: int = 0) -> str:
        """I/O タスク投入"""
        return await self.task_queue.submit_task(coro, priority=priority)

    async def execute_async_query(self, query: str, params: Optional[Dict] = None) -> Any:
        """非同期クエリ実行（デッドロック対策付き）"""
        try:
            return await asyncio.wait_for(
                self.database_manager.execute_query(query, params),
                timeout=self.deadlock_timeout
            )
        except asyncio.TimeoutError:
            logger.warning(f"クエリタイムアウト（デッドロック疑い）: {query[:100]}...")
            raise RuntimeError("データベースクエリがタイムアウトしました（デッドロック疑い）")

    async def fetch_external_data(self, url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """外部APIデータ取得"""
        return await self.http_client.get(url, params=params)

    async def send_notification(self, url: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """通知送信"""
        return await self.http_client.post(url, json_data=data)

    async def parallel_io_operations(self, operations: List[Awaitable[T]]) -> List[T]:
        """並列I/O処理実行"""
        try:
            results = await asyncio.gather(*operations, return_exceptions=True)

            # 例外が発生した場合の処理
            final_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"並列処理 {i} でエラー: {result}")
                    final_results.append(None)
                else:
                    final_results.append(result)

            return final_results

        except Exception as e:
            logger.error(f"並列I/O処理エラー: {e}")
            raise

    def get_metrics(self) -> Dict[str, Any]:
        """非同期処理メトリクス取得"""
        queue_metrics = self.task_queue.get_metrics()

        return {
            "task_queue": {
                "active_tasks": queue_metrics.active_tasks,
                "completed_tasks": queue_metrics.completed_tasks,
                "failed_tasks": queue_metrics.failed_tasks,
                "avg_execution_time": queue_metrics.avg_execution_time,
                "queue_size": queue_metrics.queue_size,
            },
            "database": {
                "engine_active": not self.database_manager.async_engine.pool.disposed() if hasattr(self.database_manager.async_engine, 'pool') else True,
            },
            "http_client": {
                "session_closed": self.http_client.session.closed,
            }
        }

    async def health_check(self) -> bool:
        """非同期システムヘルスチェック"""
        try:
            # データベース接続チェック
            await self.database_manager.execute_query("SELECT 1")

            # HTTP クライアントチェック
            # Note: 実際の環境では適切なヘルスチェックエンドポイントを使用
            # await self.http_client.get("https://httpbin.org/status/200")

            return True

        except Exception as e:
            logger.error(f"非同期システムヘルスチェック失敗: {e}")
            return False

    async def close(self):
        """リソースクリーンアップ"""
        await self.database_manager.close()
        await self.http_client.close()
        logger.info("非同期マネージャー終了")


# グローバル非同期マネージャーインスタンス
_global_async_manager: Optional[AsyncManager] = None


def get_async_manager() -> AsyncManager:
    """グローバル非同期マネージャー取得"""
    global _global_async_manager

    if _global_async_manager is None:
        raise RuntimeError("非同期マネージャーが初期化されていません")

    return _global_async_manager


async def configure_async_manager(database_url: str, max_concurrent: int = 20) -> None:
    """非同期マネージャー設定"""
    global _global_async_manager
    _global_async_manager = AsyncManager(database_url, max_concurrent)


# 便利関数
async def async_io_task(coro: Awaitable[T], priority: int = 0) -> str:
    """非同期I/Oタスク実行"""
    manager = get_async_manager()
    return await manager.submit_io_task(coro, priority)


async def async_database_query(query: str, params: Optional[Dict] = None) -> Any:
    """非同期データベースクエリ"""
    manager = get_async_manager()
    return await manager.execute_async_query(query, params)


async def async_http_get(url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    """非同期HTTP GET"""
    manager = get_async_manager()
    return await manager.fetch_external_data(url, params)


async def async_parallel_execution(operations: List[Awaitable[T]]) -> List[T]:
    """非同期並列実行"""
    manager = get_async_manager()
    return await manager.parallel_io_operations(operations)