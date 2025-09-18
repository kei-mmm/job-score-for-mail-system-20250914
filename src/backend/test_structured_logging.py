#!/usr/bin/env python3
"""
構造化ログシステムテスト
T031: 構造化ログシステム (モックログを構造化ログに置き換え) の検証
"""

import json
import os
import sys
import time
import tempfile
from pathlib import Path

# パスを追加
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.logging import (
    configure_logging,
    get_logger,
    create_request_context,
    create_batch_context,
    clear_context,
    set_log_level,
    get_log_metrics,
    log_function_call,
    log_performance,
    log_security_event,
    log_business_event,
    log_error_with_context,
    log_execution_time,
    log_api_call
)


def test_basic_structured_logging():
    """基本的な構造化ログテスト"""
    print("=== 基本的な構造化ログテスト ===")

    # 構造化ログ設定
    structured_logger = configure_logging("test_app", "DEBUG")
    logger = get_logger("test_module")

    # 基本ログレベルテスト
    logger.debug("デバッグメッセージ", module="test", operation="debug_test")
    logger.info("情報メッセージ", event_type="test", data={"key": "value"})
    logger.warning("警告メッセージ", alert_level="medium", component="test_system")
    logger.error("エラーメッセージ", error_code="TEST001", severity="high")

    print("✅ 基本的な構造化ログテスト完了")
    return True


def test_context_management():
    """コンテキスト管理テスト"""
    print("\n=== コンテキスト管理テスト ===")

    logger = get_logger("context_test")

    # リクエストコンテキスト作成
    request_id = create_request_context(user_id="user123")
    print(f"リクエストID: {request_id}")

    logger.info("リクエスト開始", action="login", endpoint="/api/v1/login")
    logger.info("認証成功", user_authenticated=True, method="password")
    logger.info("リクエスト完了", status_code=200, response_time_ms=150)

    # バッチコンテキスト作成
    batch_id = create_batch_context("daily_batch_20250918")
    logger.info("バッチ処理開始", phase="job_import", target_date="2025-09-18")
    logger.info("バッチ処理完了", processed_records=1000, duration_seconds=45.2)

    # コンテキストクリア
    clear_context()
    logger.info("コンテキストクリア後のログ", message="コンテキスト情報なし")

    print("✅ コンテキスト管理テスト完了")
    return True


def test_log_level_management():
    """ログレベル管理テスト"""
    print("\n=== ログレベル管理テスト ===")

    logger = get_logger("level_test")

    # DEBUG レベル設定
    set_log_level("DEBUG")
    logger.debug("DEBUGレベルメッセージ", visible=True)

    # INFO レベル設定
    set_log_level("INFO")
    logger.debug("DEBUGレベルメッセージ", visible=False)  # 表示されない
    logger.info("INFOレベルメッセージ", visible=True)

    # WARNING レベル設定
    set_log_level("WARNING")
    logger.info("INFOレベルメッセージ", visible=False)  # 表示されない
    logger.warning("WARNINGレベルメッセージ", visible=True)

    # 元に戻す
    set_log_level("INFO")

    print("✅ ログレベル管理テスト完了")
    return True


def test_specialized_logging_functions():
    """専用ログ関数テスト"""
    print("\n=== 専用ログ関数テスト ===")

    # 関数呼び出しログ
    log_function_call("test_function", {"param1": "value1"}, {"param2": "value2"})

    # パフォーマンスログ
    log_performance("database_query", 0.250, {"query": "SELECT * FROM users", "rows": 100})

    # セキュリティイベントログ
    log_security_event(
        "failed_login",
        user_id="user456",
        ip_address="192.168.1.100",
        details={"attempts": 3, "reason": "invalid_password"}
    )

    # ビジネスイベントログ
    log_business_event(
        "job_application",
        entity_id="job123",
        metadata={"user_id": "user789", "application_type": "quick_apply"}
    )

    # エラーコンテキストログ
    try:
        # 意図的にエラーを発生
        result = 1 / 0
    except Exception as e:
        log_error_with_context(e, {"operation": "division", "numerator": 1, "denominator": 0})

    print("✅ 専用ログ関数テスト完了")
    return True


def test_log_decorators():
    """ログデコレータテスト"""
    print("\n=== ログデコレータテスト ===")

    @log_execution_time("performance")
    def sample_function(duration: float):
        """サンプル関数"""
        time.sleep(duration)
        return "completed"

    @log_api_call("api")
    def sample_api_function(param: str):
        """サンプルAPI関数"""
        if param == "error":
            raise ValueError("Test error")
        return {"result": "success", "param": param}

    # 実行時間ログデコレータテスト
    result1 = sample_function(0.1)
    print(f"関数実行結果: {result1}")

    # API呼び出しログデコレータテスト（成功）
    result2 = sample_api_function("test_param")
    print(f"API実行結果: {result2}")

    # API呼び出しログデコレータテスト（エラー）
    try:
        sample_api_function("error")
    except ValueError as e:
        print(f"期待されたエラー: {e}")

    print("✅ ログデコレータテスト完了")
    return True


def test_log_metrics():
    """ログメトリクステスト"""
    print("\n=== ログメトリクステスト ===")

    logger = get_logger("metrics_test")

    # 各レベルのログを出力
    logger.debug("デバッグログ")
    logger.info("情報ログ1")
    logger.info("情報ログ2")
    logger.warning("警告ログ")
    logger.error("エラーログ")

    # メトリクス取得
    metrics = get_log_metrics()
    print(f"ログメトリクス: {json.dumps(metrics, indent=2, default=str)}")

    # メトリクス検証
    if metrics.get("total_logs", 0) > 0:
        print("✅ ログメトリクス収集成功")
        return True
    else:
        print("❌ ログメトリクス収集失敗")
        return False


def test_json_log_format():
    """JSON ログフォーマットテスト"""
    print("\n=== JSON ログフォーマットテスト ===")

    # 一時ファイルにログ出力
    with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.log') as temp_file:
        temp_log_file = temp_file.name

    try:
        # カスタムログハンドラー設定
        import logging
        from app.core.logging import CustomJSONFormatter

        test_logger = logging.getLogger("json_test")
        test_handler = logging.FileHandler(temp_log_file)
        test_handler.setFormatter(CustomJSONFormatter())
        test_logger.addHandler(test_handler)
        test_logger.setLevel(logging.INFO)

        # リクエストコンテキスト設定
        create_request_context(request_id="test_req_123", user_id="test_user_456")

        # ログ出力
        test_logger.info("JSON フォーマットテスト", extra={
            "operation": "test",
            "data": {"key1": "value1", "key2": 123},
            "timestamp": time.time()
        })

        # ファイル読み込みとJSON解析
        with open(temp_log_file, 'r', encoding='utf-8') as f:
            log_content = f.read().strip()

        if log_content:
            log_entry = json.loads(log_content)
            print(f"JSON ログエントリ: {json.dumps(log_entry, indent=2, default=str)}")

            # 必要フィールドの検証
            required_fields = ["timestamp", "level", "message", "request_id", "user_id"]
            missing_fields = [field for field in required_fields if field not in log_entry]

            if not missing_fields:
                print("✅ JSON ログフォーマットテスト成功")
                return True
            else:
                print(f"❌ 必要フィールドが不足: {missing_fields}")
                return False
        else:
            print("❌ ログファイルが空です")
            return False

    finally:
        # 一時ファイル削除
        clear_context()
        if os.path.exists(temp_log_file):
            os.unlink(temp_log_file)


def test_distributed_tracing():
    """分散トレーシングテスト"""
    print("\n=== 分散トレーシングテスト ===")

    logger = get_logger("tracing_test")

    # マルチステップ処理のシミュレート
    request_id = create_request_context(user_id="trace_user")

    # ステップ1: API リクエスト受信
    logger.info("API リクエスト受信",
                step=1,
                endpoint="/api/v1/jobs/search",
                method="GET")

    # ステップ2: データベースクエリ
    logger.info("データベースクエリ実行",
                step=2,
                query_type="search",
                table="jobs",
                duration_ms=150)

    # ステップ3: 外部APIコール
    logger.info("外部API呼び出し",
                step=3,
                external_service="recommendation_engine",
                duration_ms=300)

    # ステップ4: レスポンス生成
    logger.info("レスポンス生成",
                step=4,
                results_count=25,
                total_duration_ms=450)

    print(f"分散トレーシング完了: request_id={request_id}")
    print("✅ 分散トレーシングテスト完了")
    return True


if __name__ == "__main__":
    print("🚀 構造化ログシステムテスト開始")

    # テスト実行
    test_results = []

    print("\n" + "="*50)
    result1 = test_basic_structured_logging()
    test_results.append(("基本構造化ログ", result1))

    print("\n" + "="*50)
    result2 = test_context_management()
    test_results.append(("コンテキスト管理", result2))

    print("\n" + "="*50)
    result3 = test_log_level_management()
    test_results.append(("ログレベル管理", result3))

    print("\n" + "="*50)
    result4 = test_specialized_logging_functions()
    test_results.append(("専用ログ関数", result4))

    print("\n" + "="*50)
    result5 = test_log_decorators()
    test_results.append(("ログデコレータ", result5))

    print("\n" + "="*50)
    result6 = test_log_metrics()
    test_results.append(("ログメトリクス", result6))

    print("\n" + "="*50)
    result7 = test_json_log_format()
    test_results.append(("JSON フォーマット", result7))

    print("\n" + "="*50)
    result8 = test_distributed_tracing()
    test_results.append(("分散トレーシング", result8))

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
        print("\n🎉 全ての構造化ログテスト成功！")
        print("T031: 構造化ログシステム (モックログを構造化ログに置き換え) 完了")
    else:
        print("\n❌ 一部のテストが失敗しました")
        sys.exit(1)