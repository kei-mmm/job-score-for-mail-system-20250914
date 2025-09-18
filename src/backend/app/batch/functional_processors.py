"""
バッチ処理システム - 関数型アプローチ
日次マッチング処理の関数型実装

関数型設計原則:
- Pure Functions: 副作用の分離、純粋な計算ロジック
- Immutable Data: データの不変性保持
- Function Composition: パイプライン処理
- Error Handling: Result型を使った安全なエラー処理
"""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from functools import reduce
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

from sqlalchemy.orm import Session
from app.core.memory_manager import get_memory_manager, memory_monitoring, MemoryPool

logger = logging.getLogger(__name__)

# 型変数
T = TypeVar("T")
U = TypeVar("U")


class ProcessingStatus(Enum):
    """処理ステータス"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass(frozen=True)
class ProcessingResult:
    """処理結果型"""

    status: ProcessingStatus
    processed_count: int
    error_count: int
    processing_time: float
    metadata: Dict[str, Any]
    errors: List[str]


@dataclass(frozen=True)
class BatchContext:
    """バッチコンテキスト"""

    batch_id: str
    execution_date: datetime
    target_date: datetime
    config: Dict[str, Any]
    checkpoint_data: Dict[str, Any]


# Result型実装
@dataclass(frozen=True)
class Success:
    """成功結果"""

    value: T

    def is_success(self) -> bool:
        return True

    def is_failure(self) -> bool:
        return False

    def map(self, func: Callable[[T], U]) -> "Result[U]":
        try:
            return Success(func(self.value))
        except Exception as e:
            return Failure(str(e))

    def flat_map(self, func: Callable[[T], "Result[U]"]) -> "Result[U]":
        try:
            return func(self.value)
        except Exception as e:
            return Failure(str(e))


@dataclass(frozen=True)
class Failure:
    """失敗結果"""

    error: str

    def is_success(self) -> bool:
        return False

    def is_failure(self) -> bool:
        return True

    def map(self, func: Callable[[T], U]) -> "Result[U]":
        return Failure(self.error)

    def flat_map(self, func: Callable[[T], "Result[U]"]) -> "Result[U]":
        return Failure(self.error)


Result = Union[Success[T], Failure]


def success(value: T) -> Success[T]:
    """成功結果作成"""
    return Success(value)


def failure(error: str) -> Failure:
    """失敗結果作成"""
    return Failure(error)


# バッチ処理関数型
ProcessorFunction = Callable[[Session, BatchContext], Result[ProcessingResult]]


def create_batch_context(
    batch_id: str,
    execution_date: Optional[datetime] = None,
    config: Optional[Dict[str, Any]] = None,
) -> BatchContext:
    """
    バッチコンテキスト作成

    Args:
        batch_id: バッチID
        execution_date: 実行日時
        config: 設定

    Returns:
        バッチコンテキスト
    """
    if execution_date is None:
        execution_date = datetime.now()

    target_date = execution_date.replace(hour=0, minute=0, second=0, microsecond=0)

    return BatchContext(
        batch_id=batch_id,
        execution_date=execution_date,
        target_date=target_date,
        config=config or {},
        checkpoint_data={},
    )


def measure_execution_time(func: ProcessorFunction) -> ProcessorFunction:
    """
    実行時間測定デコレータ

    Args:
        func: 処理関数

    Returns:
        時間測定付き処理関数
    """

    def wrapper(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        start_time = datetime.now()

        # メモリ監視と処理実行
        with memory_monitoring(f"processor_{func.__name__}"):
            memory_manager = get_memory_manager()
            start_metrics = memory_manager.get_memory_metrics()

            result = func(db, context)

            end_metrics = memory_manager.get_memory_metrics()

        if result.is_success():
            processing_time = (datetime.now() - start_time).total_seconds()
            memory_diff = end_metrics.process_memory_mb - start_metrics.process_memory_mb

            updated_result = ProcessingResult(
                status=result.value.status,
                processed_count=result.value.processed_count,
                error_count=result.value.error_count,
                processing_time=processing_time,
                metadata={
                    **result.value.metadata,
                    "execution_start": start_time.isoformat(),
                    "execution_end": datetime.now().isoformat(),
                    "memory_usage_mb": end_metrics.process_memory_mb,
                    "memory_diff_mb": memory_diff,
                    "peak_memory_mb": end_metrics.peak_memory_mb,
                },
                errors=result.value.errors,
            )
            return success(updated_result)

        return result

    return wrapper


def log_processing_result(
    phase_name: str,
) -> Callable[[ProcessorFunction], ProcessorFunction]:
    """
    処理結果ログ出力デコレータ

    Args:
        phase_name: フェーズ名

    Returns:
        ログ出力付き処理関数
    """

    def decorator(func: ProcessorFunction) -> ProcessorFunction:
        def wrapper(db: Session, context: BatchContext) -> Result[ProcessingResult]:
            logger.info(f"{phase_name}処理開始: {context.batch_id}")

            result = func(db, context)

            if result.is_success():
                res = result.value
                logger.info(
                    f"{phase_name}処理完了: "
                    f"処理数={res.processed_count}, "
                    f"エラー数={res.error_count}, "
                    f"時間={res.processing_time:.2f}秒"
                )
            else:
                logger.error(f"{phase_name}処理失敗: {result.error}")

            return result

        return wrapper

    return decorator


def safe_processor(func: ProcessorFunction) -> ProcessorFunction:
    """
    安全な処理関数ラッパー

    Args:
        func: 処理関数

    Returns:
        例外安全な処理関数
    """

    def wrapper(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        try:
            return func(db, context)
        except Exception as e:
            logger.error(f"処理中に例外発生: {e}")
            return failure(str(e))

    return wrapper


def batch_data_in_chunks(
    data: List[T], chunk_size: int
) -> Callable[[Callable[[List[T]], U]], List[U]]:
    """
    データをチャンクに分割して処理

    Args:
        data: 処理対象データ
        chunk_size: チャンクサイズ

    Returns:
        チャンク処理関数
    """

    def process_chunks(processor: Callable[[List[T]], U]) -> List[U]:
        chunks = [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
        return list(map(processor, chunks))

    return process_chunks


def parallel_chunk_processor(
    data: List[T],
    chunk_size: int,
    processor: Callable[[List[T], Session], Result[ProcessingResult]],
    max_workers: int = 4
) -> ProcessorFunction:
    """
    メモリ効率的な並列チャンク処理

    Args:
        data: 処理対象データ
        chunk_size: チャンクサイズ
        processor: チャンク処理関数
        max_workers: 最大ワーカー数

    Returns:
        並列チャンク処理関数
    """

    def parallel_chunk(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        logger.info(f"メモリ効率的並列チャンク処理開始: データ数={len(data)}, チャンクサイズ={chunk_size}, ワーカー数={max_workers}")

        memory_manager = get_memory_manager()

        # メモリ使用量制限設定
        with memory_manager.memory_limit_context(max_memory_mb=2048):
            with memory_monitoring("parallel_chunk_processing"):
                start_time = datetime.now()

                try:
                    # メモリ効率的チャンク分割
                    chunk_generator = memory_manager.chunk_processor(data, chunk_size)
                    chunks = list(chunk_generator)

                    with ThreadPoolExecutor(max_workers=max_workers) as executor:
                        # 各チャンクを並列処理
                        future_to_chunk = {
                            executor.submit(processor, chunk, db): i
                            for i, chunk in enumerate(chunks)
                        }

                        results = []
                        failed_results = []

                        # 完了したチャンクから結果を取得
                        for future in as_completed(future_to_chunk):
                            chunk_index = future_to_chunk[future]

                            try:
                                result = future.result()

                                if result.is_failure():
                                    logger.error(f"チャンク {chunk_index+1} 処理失敗: {result.error}")
                                    failed_results.append(result)
                                else:
                                    logger.info(f"チャンク {chunk_index+1} 処理完了: {result.value.processed_count}件処理")
                                    results.append(result.value)

                                # チャンク完了後にメモリチェック
                                if not memory_manager.check_memory_usage():
                                    logger.warning("メモリ使用量が高いためガベージコレクション実行")
                                    memory_manager.force_garbage_collection()

                            except Exception as e:
                                logger.error(f"チャンク {chunk_index+1} 処理例外: {e}")
                                failed_results.append(failure(str(e)))

                        # 失敗チャンクがある場合はエラー
                        if failed_results:
                            error_messages = [r.error for r in failed_results if r.is_failure()]
                            return failure(f"並列チャンク処理中にエラーが発生: {'; '.join(error_messages)}")

                        # 結果集約
                        total_processed = sum(res.processed_count for res in results)
                        total_errors = sum(res.error_count for res in results)
                        execution_time = (datetime.now() - start_time).total_seconds()
                        all_errors = []

                        # メモリメトリクス取得
                        final_metrics = memory_manager.get_memory_metrics()

                        all_metadata = {
                            "parallel_chunk_execution": True,
                            "total_chunks": len(chunks),
                            "chunk_size": chunk_size,
                            "max_workers": max_workers,
                            "data_count": len(data),
                            "memory_optimized": True,
                            "final_memory_mb": final_metrics.process_memory_mb,
                            "peak_memory_mb": final_metrics.peak_memory_mb,
                        }

                        for res in results:
                            all_errors.extend(res.errors)
                            all_metadata.update(res.metadata)

                        final_status = (
                            ProcessingStatus.COMPLETED
                            if total_errors == 0
                            else ProcessingStatus.FAILED
                        )

                        logger.info(
                            f"メモリ効率的並列チャンク処理完了: "
                            f"総処理数={total_processed}, エラー数={total_errors}, "
                            f"実行時間={execution_time:.2f}秒, メモリ={final_metrics.process_memory_mb:.1f}MB"
                        )

                        return success(
                            ProcessingResult(
                                status=final_status,
                                processed_count=total_processed,
                                error_count=total_errors,
                                processing_time=execution_time,
                                metadata=all_metadata,
                                errors=all_errors,
                            )
                        )

                except Exception as e:
                    logger.error(f"並列チャンク処理中に予期しないエラー: {e}")
                    return failure(f"並列チャンク処理中に予期しないエラーが発生: {str(e)}")

    return parallel_chunk


def thread_safe_processor(
    base_processor: ProcessorFunction,
    session_factory: Optional[Callable[[], Session]] = None
) -> ProcessorFunction:
    """
    スレッドセーフな処理関数ラッパー

    各スレッドで新しいデータベースセッションを作成して処理を実行

    Args:
        base_processor: 元の処理関数
        session_factory: セッション作成関数（オプション）

    Returns:
        スレッドセーフな処理関数
    """

    def thread_safe(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        # 現在のスレッドIDをログに記録
        import threading
        thread_id = threading.get_ident()
        logger.debug(f"スレッド {thread_id} で処理開始")

        try:
            if session_factory:
                # 新しいセッションを作成
                with session_factory() as thread_db:
                    result = base_processor(thread_db, context)
            else:
                # 既存のセッションを使用（注意: スレッドセーフではない可能性）
                result = base_processor(db, context)

            logger.debug(f"スレッド {thread_id} で処理完了")
            return result

        except Exception as e:
            logger.error(f"スレッド {thread_id} で例外発生: {e}")
            return failure(f"スレッド処理中にエラー: {str(e)}")

    return thread_safe


def create_parallel_pipeline(
    processors: List[ProcessorFunction],
    max_workers: int = 4,
    fail_fast: bool = True
) -> ProcessorFunction:
    """
    並列パイプライン作成

    Args:
        processors: 並列実行する処理関数リスト
        max_workers: 最大ワーカー数
        fail_fast: 1つでも失敗したら全体を失敗とするか

    Returns:
        並列パイプライン処理関数
    """

    def pipeline(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        logger.info(f"並列パイプライン開始: {len(processors)}個の処理, fail_fast={fail_fast}")

        if fail_fast:
            # 高速失敗モード: 1つでも失敗したら全体を停止
            return parallel_processor(processors, max_workers)(db, context)
        else:
            # 継続実行モード: 全ての処理を実行し、結果を集約
            start_time = datetime.now()

            try:
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    future_to_processor = {
                        executor.submit(processor, db, context): i
                        for i, processor in enumerate(processors)
                    }

                    successful_results = []
                    failed_results = []

                    for future in as_completed(future_to_processor):
                        processor_index = future_to_processor[future]

                        try:
                            result = future.result()

                            if result.is_failure():
                                logger.warning(f"処理 {processor_index+1} 失敗（継続実行）: {result.error}")
                                failed_results.append(result)
                            else:
                                logger.info(f"処理 {processor_index+1} 成功: {result.value.processed_count}件処理")
                                successful_results.append(result.value)

                        except Exception as e:
                            logger.warning(f"処理 {processor_index+1} 例外（継続実行）: {e}")
                            failed_results.append(failure(str(e)))

                    # 結果集約（成功したもののみ）
                    total_processed = sum(res.processed_count for res in successful_results)
                    total_errors = sum(res.error_count for res in successful_results) + len(failed_results)
                    execution_time = (datetime.now() - start_time).total_seconds()

                    all_errors = []
                    for res in successful_results:
                        all_errors.extend(res.errors)
                    for failed_result in failed_results:
                        if failed_result.is_failure():
                            all_errors.append(failed_result.error)

                    # 部分的成功も成功とみなす
                    final_status = (
                        ProcessingStatus.COMPLETED
                        if len(successful_results) > 0
                        else ProcessingStatus.FAILED
                    )

                    all_metadata = {
                        "parallel_pipeline": True,
                        "fail_fast": fail_fast,
                        "successful_processors": len(successful_results),
                        "failed_processors": len(failed_results),
                        "total_processors": len(processors)
                    }

                    logger.info(f"並列パイプライン完了: 成功={len(successful_results)}, 失敗={len(failed_results)}")

                    return success(
                        ProcessingResult(
                            status=final_status,
                            processed_count=total_processed,
                            error_count=total_errors,
                            processing_time=execution_time,
                            metadata=all_metadata,
                            errors=all_errors,
                        )
                    )

            except Exception as e:
                logger.error(f"並列パイプライン実行中に予期しないエラー: {e}")
                return failure(f"並列パイプライン実行中に予期しないエラーが発生: {str(e)}")

    return pipeline


def compose_processors(*processors: ProcessorFunction) -> ProcessorFunction:
    """
    複数の処理関数を合成

    Args:
        processors: 処理関数リスト

    Returns:
        合成された処理関数
    """

    def composed_processor(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        results = []
        total_processed = 0
        total_errors = 0
        all_errors = []
        all_metadata = {}

        for processor in processors:
            result = processor(db, context)

            if result.is_failure():
                return result

            res = result.value
            results.append(res)
            total_processed += res.processed_count
            total_errors += res.error_count
            all_errors.extend(res.errors)
            all_metadata.update(res.metadata)

        final_status = (
            ProcessingStatus.COMPLETED
            if total_errors == 0
            else ProcessingStatus.FAILED
        )

        total_time = sum(res.processing_time for res in results)

        return success(
            ProcessingResult(
                status=final_status,
                processed_count=total_processed,
                error_count=total_errors,
                processing_time=total_time,
                metadata=all_metadata,
                errors=all_errors,
            )
        )

    return composed_processor


def conditional_processor(
    condition: Callable[[BatchContext], bool], processor: ProcessorFunction
) -> ProcessorFunction:
    """
    条件付き処理関数

    Args:
        condition: 実行条件
        processor: 処理関数

    Returns:
        条件付き処理関数
    """

    def conditional(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        if condition(context):
            return processor(db, context)
        else:
            logger.info("条件不一致のため処理をスキップ")
            return success(
                ProcessingResult(
                    status=ProcessingStatus.COMPLETED,
                    processed_count=0,
                    error_count=0,
                    processing_time=0.0,
                    metadata={"skipped": True},
                    errors=[],
                )
            )

    return conditional


def retry_processor(
    max_retries: int, delay_seconds: float = 1.0
) -> Callable[[ProcessorFunction], ProcessorFunction]:
    """
    リトライ機能付き処理関数デコレータ

    Args:
        max_retries: 最大リトライ回数
        delay_seconds: リトライ間隔

    Returns:
        リトライ機能付き処理関数
    """

    def decorator(func: ProcessorFunction) -> ProcessorFunction:
        def wrapper(db: Session, context: BatchContext) -> Result[ProcessingResult]:
            import time

            last_error = ""

            for attempt in range(max_retries + 1):
                if attempt > 0:
                    logger.info(f"リトライ実行: {attempt}/{max_retries}")
                    time.sleep(delay_seconds)

                result = func(db, context)

                if result.is_success():
                    if attempt > 0:
                        # リトライ成功の場合、メタデータに記録
                        updated_result = ProcessingResult(
                            status=result.value.status,
                            processed_count=result.value.processed_count,
                            error_count=result.value.error_count,
                            processing_time=result.value.processing_time,
                            metadata={
                                **result.value.metadata,
                                "retry_count": attempt,
                                "retry_successful": True,
                            },
                            errors=result.value.errors,
                        )
                        return success(updated_result)

                    return result

                last_error = result.error

            # 全リトライ失敗
            logger.error(f"全リトライ失敗: {last_error}")
            return failure(f"最大リトライ回数({max_retries})に達しました: {last_error}")

        return wrapper

    return decorator


def parallel_processor(
    processors: List[ProcessorFunction], max_workers: int = 4
) -> ProcessorFunction:
    """
    真の並列処理関数 (concurrent.futures使用)

    Args:
        processors: 並列実行する処理関数リスト
        max_workers: 最大ワーカー数

    Returns:
        並列処理関数
    """

    def parallel(db: Session, context: BatchContext) -> Result[ProcessingResult]:
        logger.info(f"並列処理開始: {len(processors)}個の処理, max_workers={max_workers}")

        # 各ワーカー用のデータベースセッション作成が必要な場合は
        # ここで新しいセッションを作成する
        start_time = datetime.now()

        try:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 各処理関数を並列実行
                future_to_processor = {
                    executor.submit(processor, db, context): i
                    for i, processor in enumerate(processors)
                }

                results = []
                failed_results = []

                # 完了した処理から結果を取得
                for future in as_completed(future_to_processor):
                    processor_index = future_to_processor[future]

                    try:
                        result = future.result()

                        if result.is_failure():
                            logger.error(f"並列処理 {processor_index+1} 失敗: {result.error}")
                            failed_results.append(result)
                        else:
                            logger.info(f"並列処理 {processor_index+1} 完了: {result.value.processed_count}件処理")
                            results.append(result.value)

                    except Exception as e:
                        logger.error(f"並列処理 {processor_index+1} 例外: {e}")
                        failed_results.append(failure(str(e)))

                # いずれかの処理が失敗した場合、全体を失敗とする
                if failed_results:
                    error_messages = [r.error for r in failed_results if r.is_failure()]
                    return failure(f"並列処理中にエラーが発生: {'; '.join(error_messages)}")

                # 結果集約
                total_processed = sum(res.processed_count for res in results)
                total_errors = sum(res.error_count for res in results)
                execution_time = (datetime.now() - start_time).total_seconds()
                all_errors = []
                all_metadata = {
                    "parallel_execution": True,
                    "worker_count": len(processors),
                    "max_workers": max_workers,
                    "actual_workers": len(results)
                }

                for res in results:
                    all_errors.extend(res.errors)
                    # メタデータをマージ（キー重複を避ける）
                    for key, value in res.metadata.items():
                        if key not in all_metadata:
                            all_metadata[key] = value
                        elif key.startswith("phase"):
                            # フェーズ名は配列として保存
                            if "phases" not in all_metadata:
                                all_metadata["phases"] = []
                            all_metadata["phases"].append(value)

                final_status = (
                    ProcessingStatus.COMPLETED
                    if total_errors == 0
                    else ProcessingStatus.FAILED
                )

                logger.info(f"並列処理完了: 総処理数={total_processed}, エラー数={total_errors}, 実行時間={execution_time:.2f}秒")

                return success(
                    ProcessingResult(
                        status=final_status,
                        processed_count=total_processed,
                        error_count=total_errors,
                        processing_time=execution_time,
                        metadata=all_metadata,
                        errors=all_errors,
                    )
                )

        except Exception as e:
            logger.error(f"並列処理中に予期しないエラー: {e}")
            return failure(f"並列処理中に予期しないエラーが発生: {str(e)}")

    return parallel


# バッチ処理パイプライン
def create_daily_batch_pipeline() -> ProcessorFunction:
    """
    日次バッチ処理パイプライン作成

    Returns:
        完全なバッチ処理パイプライン
    """
    # 各フェーズの処理関数を組み合わせ
    return compose_processors(
        log_processing_result("データ取込")(
            measure_execution_time(safe_processor(job_import_processor))
        ),
        log_processing_result("スコア計算")(
            measure_execution_time(safe_processor(scoring_processor))
        ),
        log_processing_result("プロファイル更新")(
            measure_execution_time(safe_processor(profile_update_processor))
        ),
        log_processing_result("マッチング")(
            measure_execution_time(safe_processor(matching_processor))
        ),
        log_processing_result("メール配信")(
            measure_execution_time(safe_processor(email_delivery_processor))
        ),
    )


# 個別処理関数の実装例
def job_import_processor(db: Session, context: BatchContext) -> Result[ProcessingResult]:
    """求人データ取込処理"""
    # 関数型の求人取込ロジック実装
    logger.info("求人データ取込処理実行")

    return success(
        ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=1000,  # 仮の値
            error_count=0,
            processing_time=0.0,
            metadata={"phase": "job_import"},
            errors=[],
        )
    )


def scoring_processor(db: Session, context: BatchContext) -> Result[ProcessingResult]:
    """スコア計算処理"""
    # 関数型のスコア計算ロジック実装
    logger.info("スコア計算処理実行")

    return success(
        ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=5000,  # 仮の値
            error_count=0,
            processing_time=0.0,
            metadata={"phase": "scoring"},
            errors=[],
        )
    )


def profile_update_processor(
    db: Session, context: BatchContext
) -> Result[ProcessingResult]:
    """プロファイル更新処理"""
    logger.info("プロファイル更新処理実行")

    return success(
        ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,  # 仮の値
            error_count=0,
            processing_time=0.0,
            metadata={"phase": "profile_update"},
            errors=[],
        )
    )


def matching_processor(db: Session, context: BatchContext) -> Result[ProcessingResult]:
    """マッチング処理"""
    logger.info("マッチング処理実行")

    return success(
        ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=10000,  # 仮の値
            error_count=0,
            processing_time=0.0,
            metadata={"phase": "matching"},
            errors=[],
        )
    )


def email_delivery_processor(
    db: Session, context: BatchContext
) -> Result[ProcessingResult]:
    """メール配信処理"""
    logger.info("メール配信処理実行")

    return success(
        ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=1000,  # 仮の値
            error_count=0,
            processing_time=0.0,
            metadata={"phase": "email_delivery"},
            errors=[],
        )
    )


# 公開API
def execute_daily_batch(
    db: Session, batch_id: Optional[str] = None, config: Optional[Dict[str, Any]] = None
) -> Result[ProcessingResult]:
    """
    日次バッチ実行

    Args:
        db: データベースセッション
        batch_id: バッチID
        config: 設定

    Returns:
        処理結果
    """
    if batch_id is None:
        batch_id = f"daily_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    context = create_batch_context(batch_id, config=config)
    pipeline = create_daily_batch_pipeline()

    return pipeline(db, context)


def execute_single_phase(
    db: Session, phase_name: str, context: Optional[BatchContext] = None
) -> Result[ProcessingResult]:
    """
    単一フェーズ実行

    Args:
        db: データベースセッション
        phase_name: フェーズ名
        context: バッチコンテキスト

    Returns:
        処理結果
    """
    if context is None:
        context = create_batch_context(f"single_{phase_name}")

    processor_map = {
        "job_import": job_import_processor,
        "scoring": scoring_processor,
        "profile_update": profile_update_processor,
        "matching": matching_processor,
        "email_delivery": email_delivery_processor,
    }

    processor = processor_map.get(phase_name)
    if processor is None:
        return failure(f"不明なフェーズ: {phase_name}")

    # デコレータ適用
    safe_processor_func = log_processing_result(phase_name)(
        measure_execution_time(safe_processor(processor))
    )

    return safe_processor_func(db, context)