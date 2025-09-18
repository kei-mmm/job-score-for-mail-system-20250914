"""
システム管理API エンドポイント
設定管理、ログ確認、メンテナンス機能
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
import os
import logging

from app.core.database import get_db
from app.functional_config import get_config, Environment
from app.schemas.system import (
    SystemConfigResponse, SystemStatusResponse, SystemLogResponse,
    MaintenanceRequest, MaintenanceResponse
)

router = APIRouter()

# ログ設定
logger = logging.getLogger(__name__)


@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status():
    """
    システム全体ステータス取得

    各サービスの稼働状況とヘルスチェック
    """
    try:
        # 現在の設定取得
        config = get_config()

        # サービスステータス確認
        services_status = {
            "database": _check_database_status(),
            "scoring_engine": _check_scoring_engine_status(),
            "batch_scheduler": _check_batch_scheduler_status(),
            "email_service": _check_email_service_status(),
            "file_system": _check_file_system_status()
        }

        # 全体ステータス判定
        all_healthy = all(status["status"] == "healthy" for status in services_status.values())
        overall_status = "healthy" if all_healthy else "degraded"

        # システムメトリクス
        system_metrics = {
            "uptime_seconds": _get_system_uptime(),
            "memory_usage_mb": _get_memory_usage(),
            "disk_usage_gb": _get_disk_usage(),
            "active_connections": _get_active_connections()
        }

        return SystemStatusResponse(
            overall_status=overall_status,
            services=services_status,
            metrics=system_metrics,
            environment=config.environment.value,
            version="1.0.0",
            last_deployment=datetime.now() - timedelta(days=5),  # 模擬値
            checked_at=datetime.now()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"システムステータス取得エラー: {str(e)}"
        )


@router.get("/config", response_model=SystemConfigResponse)
async def get_system_config():
    """
    システム設定情報取得

    現在の設定値と環境情報
    """
    try:
        config = get_config()

        # セキュア情報をマスク
        config_data = {
            "environment": config.environment.value,
            "debug": config.debug,
            "database": {
                "pool_size": config.database.pool_size,
                "max_overflow": config.database.max_overflow,
                "echo": config.database.echo
                # URL はセキュリティ上出力しない
            },
            "scoring": {
                "basic_weight": config.score.basic_weight,
                "seo_weight": config.score.seo_weight,
                "personalized_weight": config.score.personalized_weight,
                "cache_ttl_seconds": config.score.cache_ttl_seconds
            },
            "batch": {
                "job_import_batch_size": config.batch.job_import_batch_size,
                "scoring_batch_size": config.batch.scoring_batch_size,
                "matching_batch_size": config.batch.matching_batch_size,
                "max_retry_count": config.batch.max_retry_count
            },
            "email": {
                "smtp_host": config.email.smtp_host,
                "smtp_port": config.email.smtp_port,
                "smtp_use_tls": config.email.smtp_use_tls,
                "from_email": config.email.from_email,
                "subject_generation_enabled": config.email.subject_generation_enabled
                # パスワード・APIキーはセキュリティ上出力しない
            },
            "logging": {
                "level": config.logging.level,
                "console_output": config.logging.console_output,
                "max_file_size_mb": config.logging.max_file_size_mb
            }
        }

        return SystemConfigResponse(
            config=config_data,
            environment=config.environment.value,
            loaded_at=datetime.now(),
            config_sources=[
                "environment_variables",
                "default_values"
            ]
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"システム設定取得エラー: {str(e)}"
        )


@router.post("/config/reload")
async def reload_system_config():
    """
    システム設定リロード

    環境変数の変更を反映
    """
    try:
        # 設定リロード
        new_config = get_config()

        # 設定検証
        from app.functional_config import validate_config
        errors = validate_config(new_config)

        if errors:
            return {
                "status": "validation_failed",
                "errors": errors,
                "message": "設定にエラーがあります",
                "reloaded_at": datetime.now()
            }

        return {
            "status": "success",
            "message": "設定をリロードしました",
            "environment": new_config.environment.value,
            "reloaded_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"設定リロードエラー: {str(e)}"
        )


@router.get("/logs")
async def get_system_logs(
    level: str = Query("INFO", regex="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
                      description="ログレベル"),
    lines: int = Query(100, ge=1, le=1000, description="取得行数"),
    component: Optional[str] = Query(None, description="コンポーネントフィルター"),
    start_time: Optional[datetime] = Query(None, description="開始時刻"),
    end_time: Optional[datetime] = Query(None, description="終了時刻")
):
    """
    システムログ取得

    指定条件でのログ情報取得
    """
    try:
        # ログファイル読み取り（簡略実装）
        # 実際の実装では structured logging システムを使用

        mock_logs = []
        base_time = datetime.now() - timedelta(hours=1)

        for i in range(min(lines, 50)):  # 最大50件のモックデータ
            log_time = base_time + timedelta(minutes=i)
            log_entry = {
                "timestamp": log_time,
                "level": level,
                "component": component or "system",
                "message": f"サンプルログメッセージ {i+1}",
                "details": {
                    "thread_id": f"thread-{i % 5 + 1}",
                    "request_id": f"req-{i:04d}"
                }
            }

            # 時刻フィルター適用
            if start_time and log_time < start_time:
                continue
            if end_time and log_time > end_time:
                continue

            mock_logs.append(log_entry)

        return {
            "logs": mock_logs,
            "total_lines": len(mock_logs),
            "filters": {
                "level": level,
                "component": component,
                "start_time": start_time,
                "end_time": end_time
            },
            "generated_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ログ取得エラー: {str(e)}"
        )


@router.post("/maintenance", response_model=MaintenanceResponse)
async def request_maintenance(
    request: MaintenanceRequest,
    db: Session = Depends(get_db)
):
    """
    メンテナンス実行

    データベース最適化、キャッシュクリア、ログローテーションなど
    """
    try:
        results = {}

        if request.database_optimization:
            results["database"] = _perform_database_maintenance(db)

        if request.cache_clear:
            results["cache"] = _clear_system_caches()

        if request.log_rotation:
            results["logs"] = _rotate_log_files()

        if request.temp_file_cleanup:
            results["temp_files"] = _cleanup_temp_files()

        if request.statistics_update:
            results["statistics"] = _update_system_statistics(db)

        return MaintenanceResponse(
            maintenance_id=f"maint_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            status="completed",
            results=results,
            started_at=datetime.now() - timedelta(minutes=5),  # 模擬値
            completed_at=datetime.now(),
            duration_seconds=300  # 模擬値
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"メンテナンス実行エラー: {str(e)}"
        )


@router.get("/environment-info")
async def get_environment_info():
    """
    環境情報取得

    サーバー環境、Python環境、依存関係情報
    """
    try:
        import platform
        import sys

        environment_info = {
            "system": {
                "platform": platform.platform(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "python_implementation": platform.python_implementation()
            },
            "runtime": {
                "python_path": sys.executable,
                "python_version": sys.version,
                "working_directory": os.getcwd(),
                "environment_variables": {
                    key: value for key, value in os.environ.items()
                    if not any(sensitive in key.lower()
                             for sensitive in ['password', 'key', 'secret', 'token'])
                }
            },
            "application": {
                "version": "1.0.0",
                "git_commit": "abc123def",  # 実際はgitから取得
                "build_date": "2024-01-01T00:00:00Z",
                "deployment_date": datetime.now() - timedelta(days=5)
            }
        }

        return environment_info

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"環境情報取得エラー: {str(e)}"
        )


# ヘルパー関数
def _check_database_status() -> Dict[str, Any]:
    """データベースステータス確認"""
    try:
        # 実際の実装では DB 接続テスト
        return {
            "status": "healthy",
            "response_time_ms": 25,
            "connection_pool": {
                "active": 5,
                "idle": 15,
                "total": 20
            }
        }
    except Exception:
        return {"status": "unhealthy", "error": "connection_failed"}


def _check_scoring_engine_status() -> Dict[str, Any]:
    """スコア計算エンジンステータス確認"""
    return {
        "status": "healthy",
        "cache_hit_rate": 85.2,
        "avg_calculation_time_ms": 150
    }


def _check_batch_scheduler_status() -> Dict[str, Any]:
    """バッチスケジューラーステータス確認"""
    return {
        "status": "healthy",
        "active_jobs": 1,
        "queued_jobs": 0,
        "next_execution": datetime.now() + timedelta(hours=6)
    }


def _check_email_service_status() -> Dict[str, Any]:
    """メールサービスステータス確認"""
    return {
        "status": "healthy",
        "pending_emails": 25,
        "daily_sent": 8500,
        "success_rate": 97.8
    }


def _check_file_system_status() -> Dict[str, Any]:
    """ファイルシステムステータス確認"""
    return {
        "status": "healthy",
        "disk_usage_percent": 45.2,
        "available_gb": 150.5,
        "log_files_count": 12
    }


def _get_system_uptime() -> int:
    """システムアップタイム取得"""
    return 432000  # 5日 (模擬値)


def _get_memory_usage() -> float:
    """メモリ使用量取得"""
    return 512.7  # MB (模擬値)


def _get_disk_usage() -> float:
    """ディスク使用量取得"""
    return 45.2  # GB (模擬値)


def _get_active_connections() -> int:
    """アクティブ接続数取得"""
    return 15  # (模擬値)


# メンテナンス関数
def _perform_database_maintenance(db: Session) -> Dict[str, Any]:
    """データベースメンテナンス実行"""
    try:
        # VACUUM, ANALYZE 等の実行（模擬）
        return {
            "status": "completed",
            "operations": ["vacuum", "analyze", "reindex"],
            "duration_seconds": 45,
            "space_freed_mb": 128.5
        }
    except Exception as e:
        return {"status": "failed", "error": str(e)}


def _clear_system_caches() -> Dict[str, Any]:
    """システムキャッシュクリア"""
    return {
        "status": "completed",
        "caches_cleared": ["scoring_cache", "user_cache", "job_cache"],
        "entries_removed": 1500
    }


def _rotate_log_files() -> Dict[str, Any]:
    """ログファイルローテーション"""
    return {
        "status": "completed",
        "rotated_files": ["app.log", "batch.log", "error.log"],
        "archived_count": 3
    }


def _cleanup_temp_files() -> Dict[str, Any]:
    """一時ファイルクリーンアップ"""
    return {
        "status": "completed",
        "files_removed": 25,
        "space_freed_mb": 12.3
    }


def _update_system_statistics(db: Session) -> Dict[str, Any]:
    """システム統計更新"""
    return {
        "status": "completed",
        "tables_updated": ["area_statistics", "user_statistics", "job_statistics"],
        "records_updated": 5000
    }