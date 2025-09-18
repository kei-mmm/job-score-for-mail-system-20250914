#!/usr/bin/env python3
"""
リアルタイム監視機能テスト
T032: リアルタイム監視機能 (モック監視データを実際のメトリクス収集に置き換え) の検証
"""

import asyncio
import json
import time
import sys
import os
from typing import Dict, Any

# パスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.monitoring import (
    initialize_monitoring,
    get_system_monitor,
    get_application_monitor,
    get_performance_profiler,
    get_health_checker,
    get_prometheus_metrics,
    get_comprehensive_status,
    monitor_performance,
    record_request_metrics,
    record_business_metrics,
    update_app_status
)


def test_system_monitoring():
    """システム監視テスト"""
    print("=== システム監視テスト ===")

    # システム監視初期化
    system_monitor = get_system_monitor()

    # システムメトリクス収集
    metrics = system_monitor.collect_system_metrics()
    print(f"CPU使用率: {metrics.cpu_percent:.2f}%")
    print(f"メモリ使用率: {metrics.memory_percent:.2f}%")
    print(f"ディスク使用率: {metrics.disk_usage_percent:.2f}%")
    print(f"プロセス数: {metrics.process_count}")
    print(f"スレッド数: {metrics.thread_count}")

    # メトリクス検証
    assert metrics.cpu_percent >= 0 and metrics.cpu_percent <= 100
    assert metrics.memory_percent >= 0 and metrics.memory_percent <= 100
    assert metrics.disk_usage_percent >= 0 and metrics.disk_usage_percent <= 100
    assert metrics.process_count > 0

    print("✅ システム監視テスト完了")
    return True


def test_application_monitoring():
    """アプリケーション監視テスト"""
    print("\n=== アプリケーション監視テスト ===")

    app_monitor = get_application_monitor()

    # HTTPリクエスト記録
    app_monitor.record_request("GET", "/api/v1/jobs", 200, 0.150)
    app_monitor.record_request("POST", "/api/v1/users", 201, 0.280)
    app_monitor.record_request("GET", "/api/v1/analytics", 200, 0.075)
    app_monitor.record_request("POST", "/api/v1/jobs", 400, 0.050)  # エラーケース

    # アプリケーション状態更新
    app_monitor.update_application_status(
        active_connections=15,
        active_users=8,
        job_processing_count=1250,
        email_queue_size=45
    )

    # ビジネスイベント記録
    app_monitor.record_business_event("job_matched", 5)
    app_monitor.record_business_event("email_sent", 10, {"type": "job_notification"})
    app_monitor.record_business_event("user_registered", 2)

    # メトリクス収集
    metrics = app_monitor.collect_application_metrics()
    print(f"アクティブ接続数: {metrics.active_connections}")
    print(f"リクエスト総数: {metrics.request_count_total}")
    print(f"分間リクエスト率: {metrics.request_rate_per_minute}")
    print(f"平均レスポンス時間: {metrics.average_response_time_ms:.2f}ms")
    print(f"エラー率: {metrics.error_rate_percent:.2f}%")
    print(f"求人処理数: {metrics.job_processing_count}")
    print(f"メールキューサイズ: {metrics.email_queue_size}")

    # メトリクス検証
    assert metrics.active_connections == 15
    assert metrics.request_count_total >= 4
    assert metrics.error_rate_percent > 0  # エラーが記録されている
    assert metrics.job_processing_count == 1250

    print("✅ アプリケーション監視テスト完了")
    return True


def test_performance_profiling():
    """パフォーマンスプロファイリングテスト"""
    print("\n=== パフォーマンスプロファイリングテスト ===")

    profiler = get_performance_profiler()

    # 手動プロファイリング
    operation_id = profiler.start_operation("test_operation_001", "batch_job_matching")
    time.sleep(0.1)  # 処理をシミュレート
    profiler.end_operation(operation_id, {"processed_records": 1000})

    # デコレータテスト
    @monitor_performance("database_query")
    def sample_database_query(query_type: str):
        """サンプルデータベースクエリ"""
        time.sleep(0.05)  # DBクエリをシミュレート
        return f"Query result for {query_type}"

    # デコレータ付き関数実行
    result1 = sample_database_query("user_search")
    result2 = sample_database_query("job_matching")

    print(f"クエリ結果1: {result1}")
    print(f"クエリ結果2: {result2}")

    # エラーケーステスト
    @monitor_performance("error_operation")
    def error_function():
        raise ValueError("テストエラー")

    try:
        error_function()
    except ValueError as e:
        print(f"期待されたエラー: {e}")

    print("✅ パフォーマンスプロファイリングテスト完了")
    return True


async def test_health_checking():
    """ヘルスチェック機能テスト"""
    print("\n=== ヘルスチェック機能テスト ===")

    health_checker = get_health_checker()

    # ヘルスチェック関数定義
    def database_health_check():
        """データベースヘルスチェック"""
        # 実際の実装では本物のDB接続をチェック
        return {"connection": "ok", "response_time_ms": 15}

    def api_health_check():
        """API ヘルスチェック"""
        return {"status": "operational", "endpoints": 5}

    async def async_service_check():
        """非同期サービスチェック"""
        await asyncio.sleep(0.01)  # 非同期処理をシミュレート
        return {"service": "email_service", "queue_size": 10}

    def failing_health_check():
        """失敗するヘルスチェック"""
        raise Exception("サービス接続エラー")

    # ヘルスチェック登録
    health_checker.register_health_check("database", database_health_check, interval=30)
    health_checker.register_health_check("api", api_health_check, interval=60)
    health_checker.register_health_check("email_service", async_service_check, interval=45)
    health_checker.register_health_check("failing_service", failing_health_check, interval=30)

    # ヘルスチェック実行
    health_results = await health_checker.run_health_checks()

    for name, result in health_results.items():
        status = result['status'] if result else 'unknown'
        print(f"{name}: {status}")
        if result and 'details' in result:
            print(f"  詳細: {result['details']}")
        if result and 'error' in result:
            print(f"  エラー: {result['error']}")

    # 全体ヘルス状態取得
    overall_health = health_checker.get_overall_health()
    print(f"\n全体ステータス: {overall_health['status']}")
    print(f"健全チェック数: {overall_health['healthy_checks']}/{overall_health['total_checks']}")

    # ヘルス結果検証
    assert 'database' in health_results
    assert 'api' in health_results
    assert 'email_service' in health_results
    assert 'failing_service' in health_results
    assert health_results['database']['status'] == 'healthy'
    assert health_results['failing_service']['status'] == 'unhealthy'

    print("✅ ヘルスチェック機能テスト完了")
    return True


def test_prometheus_metrics():
    """Prometheusメトリクステスト"""
    print("\n=== Prometheusメトリクステスト ===")

    # メトリクス記録
    record_request_metrics("GET", "/api/v1/jobs", 200, 0.125)
    record_request_metrics("POST", "/api/v1/users", 201, 0.250)
    record_business_metrics("job_matched", 3)
    record_business_metrics("email_sent", 5, {"type": "notification"})

    # アプリケーション状態更新
    update_app_status(
        active_connections=20,
        active_users=12,
        job_processing_count=2500
    )

    # Prometheusメトリクス出力
    metrics_output = get_prometheus_metrics()
    if isinstance(metrics_output, bytes):
        metrics_output = metrics_output.decode('utf-8')

    print("Prometheusメトリクス出力例:")
    lines = metrics_output.split('\n')
    for i, line in enumerate(lines[:20]):  # 最初の20行だけ表示
        if line.strip() and not line.startswith('#'):
            print(f"  {line}")
        if i >= 10:
            break

    print(f"...（メトリクス総行数: {len(lines)}）")

    # メトリクス内容検証
    assert "http_requests_total" in metrics_output
    assert "system_cpu_usage_percent" in metrics_output
    assert "app_active_connections" in metrics_output

    print("✅ Prometheusメトリクステスト完了")
    return True


async def test_comprehensive_status():
    """包括的ステータステスト"""
    print("\n=== 包括的ステータステスト ===")

    # テストデータ準備
    record_request_metrics("GET", "/test", 200, 0.100)
    update_app_status(active_connections=5, job_processing_count=100)

    # 包括的ステータス取得
    comprehensive_status = await get_comprehensive_status()

    print("包括的ステータス:")
    print(f"  タイムスタンプ: {comprehensive_status['timestamp']}")
    print(f"  バージョン: {comprehensive_status['version']}")

    # システムメトリクス
    system_metrics = comprehensive_status['system']
    print(f"  システム - CPU: {system_metrics['cpu_percent']:.2f}%")
    print(f"  システム - メモリ: {system_metrics['memory_percent']:.2f}%")

    # アプリケーションメトリクス
    app_metrics = comprehensive_status['application']
    print(f"  アプリケーション - 接続数: {app_metrics['active_connections']}")
    print(f"  アプリケーション - 求人処理数: {app_metrics['job_processing_count']}")

    # ヘルス状態
    health_status = comprehensive_status['health']
    print(f"  ヘルス - 全体: {health_status['status']}")
    print(f"  ヘルス - チェック数: {health_status['total_checks']}")

    # ステータス検証
    assert 'timestamp' in comprehensive_status
    assert 'system' in comprehensive_status
    assert 'application' in comprehensive_status
    assert 'health' in comprehensive_status
    assert 'version' in comprehensive_status

    print("✅ 包括的ステータステスト完了")
    return True


def test_integration_monitoring():
    """統合監視テスト"""
    print("\n=== 統合監視テスト ===")

    # 実際のワークフローをシミュレート

    # 1. ユーザーログイン
    record_request_metrics("POST", "/api/v1/users/auth/login", 200, 0.180)
    record_business_metrics("user_login", 1)

    # 2. 求人検索
    record_request_metrics("GET", "/api/v1/jobs/search", 200, 0.250)

    # 3. 求人マッチング処理
    profiler = get_performance_profiler()
    match_operation = profiler.start_operation("job_match_001", "batch_job_matching")
    time.sleep(0.05)
    profiler.end_operation(match_operation, {"matches_found": 15})
    record_business_metrics("job_matched", 15)

    # 4. メール送信
    email_operation = profiler.start_operation("email_batch_001", "batch_email_sending")
    time.sleep(0.03)
    profiler.end_operation(email_operation, {"emails_sent": 15})
    record_business_metrics("email_sent", 15, {"type": "job_match_notification"})

    # 5. アプリケーション状態更新
    update_app_status(
        active_connections=25,
        active_users=18,
        job_processing_count=5000,
        email_queue_size=120
    )

    # 統合メトリクス確認
    app_monitor = get_application_monitor()
    metrics = app_monitor.collect_application_metrics()

    print("統合監視結果:")
    print(f"  総リクエスト数: {metrics.request_count_total}")
    print(f"  平均レスポンス時間: {metrics.average_response_time_ms:.2f}ms")
    print(f"  アクティブユーザー: {metrics.active_users}")
    print(f"  求人処理数: {metrics.job_processing_count}")
    print(f"  メールキューサイズ: {metrics.email_queue_size}")

    # 統合検証
    assert metrics.request_count_total >= 2
    assert metrics.active_users == 18
    assert metrics.job_processing_count == 5000

    print("✅ 統合監視テスト完了")
    return True


async def main():
    """メインテスト実行"""
    print("🚀 リアルタイム監視機能テスト開始")

    # 監視システム初期化
    initialize_monitoring(system_interval=5)  # テスト用に短縮

    # テスト実行
    test_results = []

    print("\n" + "="*50)
    result1 = test_system_monitoring()
    test_results.append(("システム監視", result1))

    print("\n" + "="*50)
    result2 = test_application_monitoring()
    test_results.append(("アプリケーション監視", result2))

    print("\n" + "="*50)
    result3 = test_performance_profiling()
    test_results.append(("パフォーマンスプロファイリング", result3))

    print("\n" + "="*50)
    result4 = await test_health_checking()
    test_results.append(("ヘルスチェック機能", result4))

    print("\n" + "="*50)
    result5 = test_prometheus_metrics()
    test_results.append(("Prometheusメトリクス", result5))

    print("\n" + "="*50)
    result6 = await test_comprehensive_status()
    test_results.append(("包括的ステータス", result6))

    print("\n" + "="*50)
    result7 = test_integration_monitoring()
    test_results.append(("統合監視", result7))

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
        print("\n🎉 全てのリアルタイム監視テスト成功！")
        print("T032: リアルタイム監視機能 (モック監視データを実際のメトリクス収集に置き換え) 完了")
        return True
    else:
        print("\n❌ 一部のテストが失敗しました")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    if not success:
        sys.exit(1)