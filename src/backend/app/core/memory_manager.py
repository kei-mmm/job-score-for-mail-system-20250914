"""
メモリ効率管理システム
大規模データ処理でのメモリ最適化とリーク検出

実装機能:
- チャンク処理 (1000件ずつ)
- メモリプール活用
- ガベージコレクション最適化
- メモリリーク検出
"""

import gc
import psutil
import resource
import weakref
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Generator, List, Optional, TypeVar, Iterator
from threading import Lock
import logging
import tracemalloc
from datetime import datetime

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass(frozen=True)
class MemoryMetrics:
    """メモリメトリクス"""

    process_memory_mb: float
    system_memory_usage_percent: float
    peak_memory_mb: float
    gc_collections: int
    object_count: int
    timestamp: datetime


@dataclass(frozen=True)
class MemoryPool:
    """メモリプール設定"""

    max_pool_size: int = 1000
    chunk_size: int = 1000
    max_memory_mb: int = 2048
    gc_threshold: int = 100


class MemoryManager:
    """
    メモリ効率管理クラス

    大規模データ処理での메モ리使用量最適化と監視
    """

    def __init__(self, pool_config: Optional[MemoryPool] = None):
        self.config = pool_config or MemoryPool()
        self._object_pools = {}
        self._weak_refs = weakref.WeakSet()
        self._lock = Lock()
        self._gc_counter = 0
        self._peak_memory = 0.0

        # メモリトレーシング開始
        if not tracemalloc.is_tracing():
            tracemalloc.start()

        logger.info(f"メモリマネージャー初期化: max_memory={self.config.max_memory_mb}MB")

    def get_memory_metrics(self) -> MemoryMetrics:
        """現在のメモリメトリクスを取得"""
        process = psutil.Process()
        memory_info = process.memory_info()

        current_memory_mb = memory_info.rss / 1024 / 1024
        self._peak_memory = max(self._peak_memory, current_memory_mb)

        return MemoryMetrics(
            process_memory_mb=current_memory_mb,
            system_memory_usage_percent=psutil.virtual_memory().percent,
            peak_memory_mb=self._peak_memory,
            gc_collections=sum(gc.get_count()),
            object_count=len(gc.get_objects()),
            timestamp=datetime.now()
        )

    def check_memory_usage(self) -> bool:
        """メモリ使用量チェック"""
        metrics = self.get_memory_metrics()

        if metrics.process_memory_mb > self.config.max_memory_mb:
            logger.warning(
                f"メモリ使用量が上限を超過: {metrics.process_memory_mb:.1f}MB > {self.config.max_memory_mb}MB"
            )
            return False

        if metrics.system_memory_usage_percent > 90:
            logger.warning(f"システムメモリ使用率が高水準: {metrics.system_memory_usage_percent:.1f}%")
            return False

        return True

    def force_garbage_collection(self) -> int:
        """強制ガベージコレクション実行"""
        before_objects = len(gc.get_objects())

        # 3世代すべてでGC実行
        collected = 0
        for generation in range(3):
            collected += gc.collect(generation)

        after_objects = len(gc.get_objects())
        freed_objects = before_objects - after_objects

        logger.debug(f"ガベージコレクション実行: {freed_objects}オブジェクト解放, {collected}サイクル回収")

        return freed_objects

    def register_object(self, obj: Any) -> None:
        """オブジェクトを追跡登録"""
        with self._lock:
            try:
                self._weak_refs.add(obj)
            except TypeError:
                # 弱参照を作成できないオブジェクト（dict, list等）の場合はスキップ
                logger.debug(f"弱参照作成不可オブジェクト: {type(obj).__name__}")

    def chunk_processor(self, data: List[T], chunk_size: Optional[int] = None) -> Iterator[List[T]]:
        """
        データをチャンクに分割して処理

        Args:
            data: 処理対象データ
            chunk_size: チャンクサイズ（Noneの場合は設定値使用）

        Yields:
            チャンクデータ
        """
        chunk_size = chunk_size or self.config.chunk_size

        logger.info(f"チャンク処理開始: データ数={len(data)}, チャンクサイズ={chunk_size}")

        for i in range(0, len(data), chunk_size):
            chunk = data[i:i + chunk_size]

            # メモリチェック
            if not self.check_memory_usage():
                logger.warning("メモリ不足のためガベージコレクション実行")
                self.force_garbage_collection()

            yield chunk

            # 定期的なGC実行
            self._gc_counter += 1
            if self._gc_counter >= self.config.gc_threshold:
                self.force_garbage_collection()
                self._gc_counter = 0

    @contextmanager
    def memory_limit_context(self, max_memory_mb: int):
        """
        メモリ制限コンテキスト

        Args:
            max_memory_mb: 最大メモリ使用量(MB)
        """
        original_limit = self.config.max_memory_mb
        self.config = MemoryPool(
            max_pool_size=self.config.max_pool_size,
            chunk_size=self.config.chunk_size,
            max_memory_mb=max_memory_mb,
            gc_threshold=self.config.gc_threshold
        )

        start_metrics = self.get_memory_metrics()
        logger.info(f"メモリ制限コンテキスト開始: {max_memory_mb}MB制限")

        try:
            yield self
        finally:
            end_metrics = self.get_memory_metrics()
            self.config = MemoryPool(
                max_pool_size=self.config.max_pool_size,
                chunk_size=self.config.chunk_size,
                max_memory_mb=original_limit,
                gc_threshold=self.config.gc_threshold
            )

            memory_diff = end_metrics.process_memory_mb - start_metrics.process_memory_mb
            logger.info(
                f"メモリ制限コンテキスト終了: メモリ差分={memory_diff:.1f}MB, "
                f"ピーク={end_metrics.peak_memory_mb:.1f}MB"
            )

    @contextmanager
    def memory_profiling_context(self, description: str = "処理"):
        """
        メモリプロファイリングコンテキスト

        Args:
            description: 処理の説明
        """
        start_time = datetime.now()
        start_metrics = self.get_memory_metrics()

        # トレースマロック開始点を設定
        snapshot_start = tracemalloc.take_snapshot()

        logger.info(f"{description}開始: メモリ={start_metrics.process_memory_mb:.1f}MB")

        try:
            yield start_metrics
        finally:
            end_time = datetime.now()
            end_metrics = self.get_memory_metrics()

            # メモリ差分分析
            snapshot_end = tracemalloc.take_snapshot()
            top_stats = snapshot_end.compare_to(snapshot_start, 'lineno')

            memory_diff = end_metrics.process_memory_mb - start_metrics.process_memory_mb
            execution_time = (end_time - start_time).total_seconds()

            logger.info(
                f"{description}完了: "
                f"メモリ差分={memory_diff:.1f}MB, "
                f"実行時間={execution_time:.2f}秒, "
                f"ピークメモリ={end_metrics.peak_memory_mb:.1f}MB"
            )

            # 大きなメモリ増加の場合は詳細ログ
            if memory_diff > 100:  # 100MB以上の増加
                logger.warning(f"大きなメモリ増加を検出: {memory_diff:.1f}MB")

                # トップ5のメモリ消費箇所をログ出力
                for index, stat in enumerate(top_stats[:5]):
                    logger.warning(f"メモリ増加 {index+1}: {stat}")

    def detect_memory_leaks(self) -> List[str]:
        """
        メモリリーク検出

        Returns:
            検出されたリークの詳細リスト
        """
        leaks = []

        # ガベージコレクション後の到達不可能オブジェクト検出
        unreachable_before = gc.collect()

        # 弱参照チェック
        with self._lock:
            dead_refs = [ref for ref in self._weak_refs if ref() is None]
            if dead_refs:
                leaks.append(f"弱参照の死亡オブジェクト: {len(dead_refs)}個")

        # 循環参照検出
        gc.set_debug(gc.DEBUG_SAVEALL)
        unreachable_after = gc.collect()

        if unreachable_after > 0:
            leaks.append(f"循環参照オブジェクト: {unreachable_after}個")

            # 詳細分析
            for obj in gc.garbage:
                obj_type = type(obj).__name__
                leaks.append(f"ガベージオブジェクト: {obj_type}")

        gc.set_debug(0)  # デバッグモード解除

        if leaks:
            logger.warning(f"メモリリーク検出: {len(leaks)}件")
            for leak in leaks:
                logger.warning(f"  - {leak}")

        return leaks

    def get_memory_usage_report(self) -> str:
        """メモリ使用状況レポート生成"""
        metrics = self.get_memory_metrics()

        # リソース使用量取得
        rusage = resource.getrusage(resource.RUSAGE_SELF)

        report = f"""
=== メモリ使用状況レポート ===
プロセスメモリ: {metrics.process_memory_mb:.1f} MB
ピークメモリ: {metrics.peak_memory_mb:.1f} MB
システムメモリ使用率: {metrics.system_memory_usage_percent:.1f}%
オブジェクト数: {metrics.object_count:,}
GC実行回数: {metrics.gc_collections}

=== リソース統計 ===
最大RSS: {rusage.ru_maxrss / 1024:.1f} MB (macOS: KB単位)
ページフォルト: {rusage.ru_majflt}
マイナーフォルト: {rusage.ru_minflt}
ファイルシステム入力: {rusage.ru_inblock}
ファイルシステム出力: {rusage.ru_oublock}

=== 制限設定 ===
最大メモリ制限: {self.config.max_memory_mb} MB
チャンクサイズ: {self.config.chunk_size}
GC閾値: {self.config.gc_threshold}
プール最大サイズ: {self.config.max_pool_size}
"""
        return report.strip()


# グローバルメモリマネージャーインスタンス
_global_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """グローバルメモリマネージャー取得"""
    global _global_memory_manager

    if _global_memory_manager is None:
        _global_memory_manager = MemoryManager()

    return _global_memory_manager


def configure_memory_manager(config: MemoryPool) -> None:
    """メモリマネージャー設定"""
    global _global_memory_manager
    _global_memory_manager = MemoryManager(config)


# 便利関数
def memory_efficient_processor(data: List[T], chunk_size: int = 1000) -> Iterator[List[T]]:
    """メモリ効率的な処理関数"""
    manager = get_memory_manager()
    return manager.chunk_processor(data, chunk_size)


@contextmanager
def memory_monitoring(description: str = "処理"):
    """メモリ監視コンテキスト"""
    manager = get_memory_manager()
    with manager.memory_profiling_context(description):
        yield


def check_memory_health() -> bool:
    """メモリヘルスチェック"""
    manager = get_memory_manager()

    # メモリ使用量チェック
    if not manager.check_memory_usage():
        return False

    # メモリリーク検出
    leaks = manager.detect_memory_leaks()
    if leaks:
        logger.error(f"メモリリークが検出されました: {len(leaks)}件")
        return False

    return True


def generate_memory_report() -> str:
    """メモリレポート生成"""
    manager = get_memory_manager()
    return manager.get_memory_usage_report()