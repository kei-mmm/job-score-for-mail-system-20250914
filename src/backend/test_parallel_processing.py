#!/usr/bin/env python3
"""
並列処理実装のテスト
T028: 真の並列処理実装 (concurrent.futures) の検証
"""

import time
import pytest
from unittest.mock import Mock
from sqlalchemy.orm import Session

# テスト対象モジュールのインポート
from app.batch.functional_processors import (
    parallel_processor,
    parallel_chunk_processor,
    create_parallel_pipeline,
    thread_safe_processor,
    create_batch_context,
    success,
    failure,
    ProcessingResult,
    ProcessingStatus,
)


def test_parallel_processor_success():
    """並列処理関数の成功ケース"""

    def mock_processor_1(db: Session, context):
        time.sleep(0.1)  # 100ms待機（実際の処理をシミュレート）
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "test1"},
            errors=[]
        ))

    def mock_processor_2(db: Session, context):
        time.sleep(0.1)  # 100ms待機
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=200,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "test2"},
            errors=[]
        ))

    def mock_processor_3(db: Session, context):
        time.sleep(0.1)  # 100ms待機
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=150,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "test3"},
            errors=[]
        ))

    # 並列処理実行
    processors = [mock_processor_1, mock_processor_2, mock_processor_3]
    parallel_func = parallel_processor(processors, max_workers=3)

    db_mock = Mock()
    context = create_batch_context("test_parallel")

    start_time = time.time()
    result = parallel_func(db_mock, context)
    execution_time = time.time() - start_time

    # 結果検証
    assert result.is_success()
    assert result.value.status == ProcessingStatus.COMPLETED
    assert result.value.processed_count == 450  # 100 + 200 + 150
    assert result.value.error_count == 0

    # 並列実行の効果確認（約0.1秒で完了するはず、順次実行なら0.3秒）
    assert execution_time < 0.25, f"並列処理が効いていない: {execution_time}秒"

    # メタデータ確認
    assert result.value.metadata["parallel_execution"] is True
    assert result.value.metadata["worker_count"] == 3
    assert result.value.metadata["max_workers"] == 3


def test_parallel_processor_with_failure():
    """並列処理での失敗ケース"""

    def success_processor(db: Session, context):
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "success"},
            errors=[]
        ))

    def failure_processor(db: Session, context):
        return failure("意図的なエラー")

    processors = [success_processor, failure_processor]
    parallel_func = parallel_processor(processors, max_workers=2)

    db_mock = Mock()
    context = create_batch_context("test_failure")

    result = parallel_func(db_mock, context)

    # 1つでも失敗すると全体が失敗
    assert result.is_failure()
    assert "意図的なエラー" in result.error


def test_parallel_chunk_processor():
    """並列チャンク処理のテスト"""

    def chunk_processor(chunk_data, db):
        # チャンクデータを処理（データ数をそのまま処理数とする）
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=len(chunk_data),
            error_count=0,
            processing_time=0.05,
            metadata={"chunk_size": len(chunk_data)},
            errors=[]
        ))

    # 1000件のデータを100件ずつのチャンクで並列処理
    test_data = list(range(1000))
    chunk_func = parallel_chunk_processor(
        data=test_data,
        chunk_size=100,
        processor=chunk_processor,
        max_workers=4
    )

    db_mock = Mock()
    context = create_batch_context("test_chunk")

    start_time = time.time()
    result = chunk_func(db_mock, context)
    execution_time = time.time() - start_time

    # 結果検証
    assert result.is_success()
    assert result.value.processed_count == 1000  # 全データが処理される
    assert result.value.metadata["parallel_chunk_execution"] is True
    assert result.value.metadata["total_chunks"] == 10  # 1000 / 100 = 10
    assert result.value.metadata["chunk_size"] == 100

    print(f"チャンク処理時間: {execution_time:.3f}秒")


def test_create_parallel_pipeline_fail_fast():
    """並列パイプライン（fail_fast=True）のテスト"""

    def quick_success(db: Session, context):
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=50,
            error_count=0,
            processing_time=0.01,
            metadata={"type": "quick"},
            errors=[]
        ))

    def slow_failure(db: Session, context):
        time.sleep(0.2)  # 遅い処理
        return failure("遅い失敗処理")

    processors = [quick_success, slow_failure]
    pipeline = create_parallel_pipeline(processors, max_workers=2, fail_fast=True)

    db_mock = Mock()
    context = create_batch_context("test_pipeline")

    result = pipeline(db_mock, context)

    # fail_fastなので失敗
    assert result.is_failure()


def test_create_parallel_pipeline_continue_on_failure():
    """並列パイプライン（fail_fast=False）のテスト"""

    def success_processor(db: Session, context):
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=0,
            processing_time=0.05,
            metadata={"type": "success"},
            errors=[]
        ))

    def failure_processor(db: Session, context):
        return failure("部分的な失敗")

    processors = [success_processor, failure_processor, success_processor]
    pipeline = create_parallel_pipeline(processors, max_workers=3, fail_fast=False)

    db_mock = Mock()
    context = create_batch_context("test_continue")

    result = pipeline(db_mock, context)

    # 部分的成功として扱われる
    assert result.is_success()
    assert result.value.processed_count == 200  # 成功した2つの処理の合計
    assert result.value.metadata["successful_processors"] == 2
    assert result.value.metadata["failed_processors"] == 1


def test_thread_safe_processor():
    """スレッドセーフ処理のテスト"""

    import threading

    execution_threads = []

    def base_processor(db: Session, context):
        # 現在のスレッドIDを記録
        thread_id = threading.get_ident()
        execution_threads.append(thread_id)

        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=1,
            error_count=0,
            processing_time=0.01,
            metadata={"thread_id": thread_id},
            errors=[]
        ))

    # スレッドセーフラッパーを適用
    safe_processor = thread_safe_processor(base_processor)

    # 並列実行でスレッドセーフ処理をテスト
    processors = [safe_processor, safe_processor, safe_processor]
    parallel_func = parallel_processor(processors, max_workers=3)

    db_mock = Mock()
    context = create_batch_context("test_thread_safe")

    result = parallel_func(db_mock, context)

    # 結果検証
    assert result.is_success()
    assert result.value.processed_count == 3

    # 異なるスレッドで実行されたことを確認
    unique_threads = set(execution_threads)
    assert len(unique_threads) >= 2, f"並列実行されていない: {execution_threads}"


if __name__ == "__main__":
    print("=== 並列処理実装テスト開始 ===")

    print("\n1. 基本並列処理テスト")
    test_parallel_processor_success()
    print("✅ 基本並列処理テスト成功")

    print("\n2. 並列処理失敗ケーステスト")
    test_parallel_processor_with_failure()
    print("✅ 並列処理失敗ケーステスト成功")

    print("\n3. 並列チャンク処理テスト")
    test_parallel_chunk_processor()
    print("✅ 並列チャンク処理テスト成功")

    print("\n4. 並列パイプライン（fail_fast）テスト")
    test_create_parallel_pipeline_fail_fast()
    print("✅ 並列パイプライン（fail_fast）テスト成功")

    print("\n5. 並列パイプライン（継続実行）テスト")
    test_create_parallel_pipeline_continue_on_failure()
    print("✅ 並列パイプライン（継続実行）テスト成功")

    print("\n6. スレッドセーフ処理テスト")
    test_thread_safe_processor()
    print("✅ スレッドセーフ処理テスト成功")

    print("\n=== 全てのテスト成功！真の並列処理が実装されました ===")
    print("🚀 T028: 真の並列処理実装 (concurrent.futures) 完了")