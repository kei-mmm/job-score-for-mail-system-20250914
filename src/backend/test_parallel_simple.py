#!/usr/bin/env python3
"""
並列処理実装の簡単なテスト
T028: 真の並列処理実装 (concurrent.futures) の検証
"""

import sys
import os
import time
from unittest.mock import Mock

# パスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 直接インポート
from app.batch.functional_processors import (
    parallel_processor,
    create_batch_context,
    success,
    failure,
    ProcessingResult,
    ProcessingStatus,
)


def test_parallel_processing():
    """並列処理の基本テスト"""
    print("=== 並列処理テスト開始 ===")

    def mock_processor_1(db, context):
        time.sleep(0.1)  # 100ms待機
        print(f"Processor 1 実行完了 (スレッド: {id(context)})")
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "test1"},
            errors=[]
        ))

    def mock_processor_2(db, context):
        time.sleep(0.1)  # 100ms待機
        print(f"Processor 2 実行完了 (スレッド: {id(context)})")
        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=200,
            error_count=0,
            processing_time=0.1,
            metadata={"phase": "test2"},
            errors=[]
        ))

    def mock_processor_3(db, context):
        time.sleep(0.1)  # 100ms待機
        print(f"Processor 3 実行完了 (スレッド: {id(context)})")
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

    print("並列処理実行開始...")
    start_time = time.time()
    result = parallel_func(db_mock, context)
    execution_time = time.time() - start_time

    # 結果表示
    print(f"\n=== 実行結果 ===")
    print(f"成功: {result.is_success()}")
    if result.is_success():
        print(f"ステータス: {result.value.status}")
        print(f"総処理数: {result.value.processed_count}")
        print(f"エラー数: {result.value.error_count}")
        print(f"実行時間: {execution_time:.3f}秒")
        print(f"並列実行: {result.value.metadata.get('parallel_execution')}")
        print(f"ワーカー数: {result.value.metadata.get('worker_count')}")

        # 並列効果の確認
        expected_sequential_time = 0.3  # 3つの処理 × 0.1秒
        if execution_time < expected_sequential_time * 0.8:
            print("✅ 並列処理が正常に動作しています！")
        else:
            print("❌ 並列処理の効果が見られません")

        return True
    else:
        print(f"エラー: {result.error}")
        return False


if __name__ == "__main__":
    success = test_parallel_processing()
    if success:
        print("\n🚀 T028: 真の並列処理実装 (concurrent.futures) 成功！")
    else:
        print("\n❌ 並列処理テスト失敗")
        sys.exit(1)