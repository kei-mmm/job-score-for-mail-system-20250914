#!/usr/bin/env python3
"""
非同期処理実装テスト
T030: 非同期処理強化 (I/O集約処理の非同期化) の検証
"""

import asyncio
import sys
import os
import time
from typing import List, Dict, Any

# パスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.async_manager import (
    AsyncManager,
    AsyncTaskQueue,
    AsyncDatabaseManager,
    AsyncHTTPClient,
    configure_async_manager,
    get_async_manager,
    async_io_task,
    async_parallel_execution
)


async def test_async_task_queue():
    """非同期タスクキューのテスト"""
    print("=== 非同期タスクキューテスト ===")

    task_queue = AsyncTaskQueue(max_concurrent=3, max_queue_size=10)

    async def sample_task(task_id: int, delay: float) -> str:
        """サンプルタスク"""
        await asyncio.sleep(delay)
        return f"Task {task_id} completed"

    # 複数タスクを投入
    task_ids = []
    for i in range(5):
        task_id = await task_queue.submit_task(
            sample_task(i, 0.1),
            priority=i % 3  # 優先度を設定
        )
        task_ids.append(task_id)

    print(f"投入タスク数: {len(task_ids)}")

    # タスク完了まで待機
    await asyncio.sleep(1.0)

    # 結果確認
    completed_count = 0
    for task_id in task_ids:
        result = await task_queue.get_task_result(task_id)
        if result and result.status.value == "completed":
            completed_count += 1

    metrics = task_queue.get_metrics()
    print(f"完了タスク数: {completed_count}/{len(task_ids)}")
    print(f"平均実行時間: {metrics.avg_execution_time:.3f}秒")

    if completed_count == len(task_ids):
        print("✅ 非同期タスクキューテスト成功")
        return True
    else:
        print("❌ 非同期タスクキューテスト失敗")
        return False


async def test_async_http_client():
    """非同期HTTPクライアントのテスト"""
    print("\n=== 非同期HTTPクライアントテスト ===")

    http_client = AsyncHTTPClient(timeout=10, max_connections=5)

    try:
        # 複数のHTTPリクエストを並列実行
        urls = [
            "https://httpbin.org/delay/1",
            "https://httpbin.org/json",
            "https://httpbin.org/status/200"
        ]

        start_time = time.time()

        # 並列リクエスト実行
        tasks = [http_client.get(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        execution_time = time.time() - start_time

        successful_requests = 0
        for i, result in enumerate(results):
            if not isinstance(result, Exception):
                successful_requests += 1
                print(f"リクエスト {i+1} 成功")
            else:
                print(f"リクエスト {i+1} 失敗: {result}")

        print(f"成功リクエスト数: {successful_requests}/{len(urls)}")
        print(f"並列実行時間: {execution_time:.2f}秒")

        # 順次実行なら約3秒、並列実行なら約1秒
        if execution_time < 2.5 and successful_requests > 0:
            print("✅ 非同期HTTPクライアントテスト成功")
            return True
        else:
            print("❌ 非同期HTTPクライアントテスト失敗")
            return False

    except Exception as e:
        print(f"HTTPクライアントテストエラー: {e}")
        return False

    finally:
        await http_client.close()


async def test_async_database_operations():
    """非同期データベース操作のテスト"""
    print("\n=== 非同期データベース操作テスト ===")

    # SQLiteの場合のテスト用データベースURL
    test_db_url = "sqlite+aiosqlite:///./test_async.db"

    try:
        db_manager = AsyncDatabaseManager(test_db_url, pool_size=5)

        # テストテーブル作成
        create_table_query = """
        CREATE TABLE IF NOT EXISTS test_async_jobs (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """

        await db_manager.execute_query(create_table_query)
        print("テストテーブル作成完了")

        # 複数レコードを並列挿入
        insert_queries = []
        params_list = []

        for i in range(10):
            query = "INSERT INTO test_async_jobs (title, company) VALUES (:title, :company)"
            params = {
                "title": f"Job Title {i}",
                "company": f"Company {i}"
            }
            insert_queries.append(query)
            params_list.append(params)

        start_time = time.time()
        await db_manager.execute_batch_queries(insert_queries, params_list)
        insert_time = time.time() - start_time

        print(f"並列挿入完了: 10件, {insert_time:.3f}秒")

        # データ検索
        select_query = "SELECT COUNT(*) FROM test_async_jobs"
        result = await db_manager.execute_query(select_query)
        record_count = result[0][0] if result and len(result) > 0 else 0

        print(f"挿入済みレコード数: {record_count}")

        # クリーンアップ
        await db_manager.execute_query("DROP TABLE test_async_jobs")
        await db_manager.close()

        if record_count >= 10:
            print("✅ 非同期データベース操作テスト成功")
            return True
        else:
            print("❌ 非同期データベース操作テスト失敗")
            return False

    except Exception as e:
        print(f"データベース操作テストエラー: {e}")
        return False


async def test_async_manager_integration():
    """非同期マネージャー統合テスト"""
    print("\n=== 非同期マネージャー統合テスト ===")

    test_db_url = "sqlite+aiosqlite:///./test_integration.db"

    try:
        # 非同期マネージャー設定
        await configure_async_manager(test_db_url, max_concurrent=5)
        async_manager = get_async_manager()

        print("非同期マネージャー初期化完了")

        # 複合的な非同期処理をテスト
        async def complex_io_task(task_id: int) -> Dict[str, Any]:
            """複合I/Oタスク"""
            # データベース操作
            query = "SELECT 1 as result"
            db_result = await async_manager.execute_async_query(query)

            # 模擬HTTP リクエスト（実際のAPIの代わり）
            await asyncio.sleep(0.1)  # HTTP リクエストのシミュレート

            return {
                "task_id": task_id,
                "db_result": db_result[0][0] if db_result and len(db_result) > 0 else None,
                "status": "completed"
            }

        # 複数の複合タスクを並列実行
        start_time = time.time()

        tasks = [complex_io_task(i) for i in range(5)]
        results = await async_parallel_execution(tasks)

        execution_time = time.time() - start_time

        successful_tasks = sum(1 for result in results if result and result.get("status") == "completed")

        print(f"成功タスク数: {successful_tasks}/{len(tasks)}")
        print(f"統合テスト実行時間: {execution_time:.3f}秒")

        # メトリクス確認
        metrics = async_manager.get_metrics()
        print(f"メトリクス: {metrics}")

        # ヘルスチェック
        health_status = await async_manager.health_check()
        print(f"ヘルスチェック: {'正常' if health_status else '異常'}")

        # クリーンアップ
        await async_manager.close()

        if successful_tasks == len(tasks) and health_status:
            print("✅ 非同期マネージャー統合テスト成功")
            return True
        else:
            print("❌ 非同期マネージャー統合テスト失敗")
            return False

    except Exception as e:
        print(f"統合テストエラー: {e}")
        return False


async def test_deadlock_prevention():
    """デッドロック防止テスト"""
    print("\n=== デッドロック防止テスト ===")

    test_db_url = "sqlite+aiosqlite:///./test_deadlock.db"

    try:
        await configure_async_manager(test_db_url, max_concurrent=3)
        async_manager = get_async_manager()

        # テストテーブル作成
        create_table = """
        CREATE TABLE IF NOT EXISTS test_locks (
            id INTEGER PRIMARY KEY,
            value INTEGER,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        await async_manager.execute_async_query(create_table)

        # 初期データ挿入
        await async_manager.execute_async_query(
            "INSERT OR REPLACE INTO test_locks (id, value) VALUES (1, 0)"
        )

        async def concurrent_update_task(task_id: int) -> bool:
            """同時更新タスク（デッドロック発生可能性あり）"""
            try:
                # 複数のクエリを実行（トランザクション）
                query1 = "UPDATE test_locks SET value = value + 1 WHERE id = 1"
                query2 = "SELECT value FROM test_locks WHERE id = 1"

                # タイムアウト付きで実行（デッドロック対策）
                await async_manager.execute_async_query(query1)
                result = await async_manager.execute_async_query(query2)

                return True

            except Exception as e:
                print(f"タスク {task_id} でエラー: {e}")
                return False

        # 複数タスクを同時実行（デッドロック検証）
        start_time = time.time()

        tasks = [concurrent_update_task(i) for i in range(5)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        execution_time = time.time() - start_time

        successful_tasks = sum(1 for result in results if result is True)
        print(f"成功タスク数: {successful_tasks}/{len(tasks)}")
        print(f"デッドロック防止テスト実行時間: {execution_time:.3f}秒")

        # 最終値確認
        final_result = await async_manager.execute_async_query(
            "SELECT value FROM test_locks WHERE id = 1"
        )
        final_value = final_result[0][0] if final_result and len(final_result) > 0 else 0
        print(f"最終値: {final_value}")

        # クリーンアップ
        await async_manager.execute_async_query("DROP TABLE test_locks")
        await async_manager.close()

        # タイムアウトエラーが発生せず、適切に処理された場合成功
        if execution_time < 10.0 and successful_tasks > 0:
            print("✅ デッドロック防止テスト成功")
            return True
        else:
            print("❌ デッドロック防止テスト失敗")
            return False

    except Exception as e:
        print(f"デッドロック防止テストエラー: {e}")
        return False


async def main():
    """メインテスト実行"""
    print("🚀 非同期処理強化テスト開始")

    test_results = []

    print("\n" + "="*50)
    result1 = await test_async_task_queue()
    test_results.append(("タスクキュー", result1))

    print("\n" + "="*50)
    result2 = await test_async_http_client()
    test_results.append(("HTTPクライアント", result2))

    print("\n" + "="*50)
    result3 = await test_async_database_operations()
    test_results.append(("データベース操作", result3))

    print("\n" + "="*50)
    result4 = await test_async_manager_integration()
    test_results.append(("マネージャー統合", result4))

    print("\n" + "="*50)
    result5 = await test_deadlock_prevention()
    test_results.append(("デッドロック防止", result5))

    # 結果サマリー
    print("\n" + "="*50)
    print("=== テスト結果サマリー ===")

    all_passed = True
    for test_name, result in test_results:
        status = "✅ 成功" if result else "❌ 失敗"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False

    if all_passed:
        print("\n🎉 全ての非同期処理テスト成功！")
        print("T030: 非同期処理強化 (I/O集約処理の非同期化) 完了")
        return 0
    else:
        print("\n❌ 一部のテストが失敗しました")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)