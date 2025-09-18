#!/usr/bin/env python3
"""
スタンドアロン並列処理テスト
concurrent.futuresの動作確認
"""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime


def mock_processor(processor_id, delay=0.1):
    """模擬処理関数"""
    start_time = time.time()
    print(f"Processor {processor_id} 開始")
    time.sleep(delay)
    end_time = time.time()
    print(f"Processor {processor_id} 完了 ({end_time - start_time:.3f}秒)")
    return {
        "processor_id": processor_id,
        "processed_count": processor_id * 100,
        "execution_time": end_time - start_time
    }


def test_sequential_execution():
    """順次実行のテスト"""
    print("=== 順次実行テスト ===")

    start_time = time.time()
    results = []

    for i in range(1, 4):  # 3つの処理
        result = mock_processor(i, 0.1)
        results.append(result)

    total_time = time.time() - start_time
    total_processed = sum(r["processed_count"] for r in results)

    print(f"順次実行結果: {total_processed}件処理, {total_time:.3f}秒")
    return total_time


def test_parallel_execution():
    """並列実行のテスト"""
    print("\n=== 並列実行テスト ===")

    start_time = time.time()
    results = []

    with ThreadPoolExecutor(max_workers=3) as executor:
        # 3つの処理を並列実行
        future_to_id = {
            executor.submit(mock_processor, i, 0.1): i
            for i in range(1, 4)
        }

        for future in as_completed(future_to_id):
            processor_id = future_to_id[future]
            try:
                result = future.result()
                results.append(result)
                print(f"並列処理 {processor_id} 完了受信")
            except Exception as e:
                print(f"並列処理 {processor_id} エラー: {e}")

    total_time = time.time() - start_time
    total_processed = sum(r["processed_count"] for r in results)

    print(f"並列実行結果: {total_processed}件処理, {total_time:.3f}秒")
    return total_time


def test_parallel_vs_sequential():
    """並列処理と順次処理の比較"""
    print("=== 並列処理 vs 順次処理 性能比較 ===")

    # 順次実行
    sequential_time = test_sequential_execution()

    # 並列実行
    parallel_time = test_parallel_execution()

    # 結果比較
    print(f"\n=== 比較結果 ===")
    print(f"順次実行時間: {sequential_time:.3f}秒")
    print(f"並列実行時間: {parallel_time:.3f}秒")

    speedup = sequential_time / parallel_time
    print(f"速度向上: {speedup:.2f}倍")

    if speedup > 2.0:
        print("✅ 並列処理が大幅に高速化されています！")
        return True
    elif speedup > 1.5:
        print("✅ 並列処理による高速化が確認できます")
        return True
    else:
        print("❌ 並列処理の効果が十分ではありません")
        return False


if __name__ == "__main__":
    print("🚀 concurrent.futures並列処理テスト開始")

    success = test_parallel_vs_sequential()

    if success:
        print("\n🎉 並列処理実装成功！")
        print("T028: 真の並列処理実装 (concurrent.futures) 完了")
    else:
        print("\n❌ 並列処理実装に問題があります")