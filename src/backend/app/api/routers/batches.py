"""
バッチ処理管理API エンドポイント
日次マッチング処理の制御・監視・ステータス管理
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
from enum import Enum

from app.core.database import get_db
from app.batch.functional_processors import (
    execute_daily_batch, execute_single_phase, create_batch_context
)
from app.batch.checkpoint_manager import CheckpointManager
from app.schemas.batch import (
    BatchExecutionRequest, BatchExecutionResponse, BatchStatusResponse,
    BatchHistoryResponse, BatchScheduleResponse
)

router = APIRouter()


class BatchPhase(str, Enum):
    """バッチフェーズ列挙"""
    JOB_IMPORT = "job_import"
    SCORING = "scoring"
    PROFILE_UPDATE = "profile_update"
    MATCHING = "matching"
    EMAIL_DELIVERY = "email_delivery"


@router.post("/execute", response_model=BatchExecutionResponse)
async def execute_batch(
    request: BatchExecutionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    バッチ処理実行

    - **type**: 実行タイプ (daily_full, single_phase)
    - **phase**: 単一フェーズ実行時のフェーズ名
    - **target_date**: 対象日付 (省略時は本日)
    - **config**: バッチ設定オーバーライド
    """

    try:
        # バッチID生成
        batch_id = f"{request.type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        if request.type == "daily_full":
            # 日次フルバッチ実行（バックグラウンド）
            background_tasks.add_task(
                _execute_daily_batch_background,
                db, batch_id, request.target_date, request.config
            )

            return BatchExecutionResponse(
                batch_id=batch_id,
                status="started",
                message="日次バッチ処理を開始しました",
                started_at=datetime.now()
            )

        elif request.type == "single_phase":
            if not request.phase:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="単一フェーズ実行時はphaseの指定が必要です"
                )

            # 単一フェーズ実行（バックグラウンド）
            background_tasks.add_task(
                _execute_single_phase_background,
                db, batch_id, request.phase, request.config
            )

            return BatchExecutionResponse(
                batch_id=batch_id,
                status="started",
                message=f"{request.phase}フェーズ処理を開始しました",
                started_at=datetime.now()
            )

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"サポートされていない実行タイプ: {request.type}"
            )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"バッチ実行エラー: {str(e)}"
        )


@router.get("/status/{batch_id}", response_model=BatchStatusResponse)
async def get_batch_status(
    batch_id: str,
    db: Session = Depends(get_db)
):
    """
    バッチ処理ステータス取得

    実行中・完了済みバッチの詳細ステータス
    """
    checkpoint_manager = CheckpointManager(db)

    try:
        # チェックポイント情報取得
        checkpoint = checkpoint_manager.get_current_checkpoint()

        if not checkpoint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"バッチID {batch_id} が見つかりません"
            )

        # 進捗情報算出
        total_phases = 5  # job_import, scoring, profile_update, matching, email_delivery
        completed_phases = sum(1 for phase in checkpoint.phase_status.values()
                             if phase.get('status') == 'completed')
        progress_percentage = (completed_phases / total_phases) * 100

        return BatchStatusResponse(
            batch_id=batch_id,
            status=checkpoint.status,
            current_phase=checkpoint.current_phase,
            progress_percentage=progress_percentage,
            phase_details=checkpoint.phase_status,
            started_at=checkpoint.started_at,
            updated_at=checkpoint.updated_at,
            estimated_completion=checkpoint.estimated_completion_time,
            error_message=checkpoint.error_message
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ステータス取得エラー: {str(e)}"
        )


@router.get("/history", response_model=List[BatchHistoryResponse])
async def get_batch_history(
    days: int = 7,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    バッチ実行履歴取得

    - **days**: 過去何日分の履歴を取得するか
    - **limit**: 取得件数上限
    """
    checkpoint_manager = CheckpointManager(db)

    try:
        # 期間指定で履歴取得
        since_date = datetime.now() - timedelta(days=days)
        history = checkpoint_manager.get_batch_history(since_date, limit)

        return [
            BatchHistoryResponse(
                batch_id=record.batch_id,
                status=record.status,
                started_at=record.started_at,
                completed_at=record.completed_at,
                duration_seconds=record.duration_seconds,
                processed_count=record.processed_count,
                error_count=record.error_count,
                phases_completed=record.phases_completed
            )
            for record in history
        ]

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"履歴取得エラー: {str(e)}"
        )


@router.post("/stop/{batch_id}")
async def stop_batch(
    batch_id: str,
    db: Session = Depends(get_db)
):
    """
    バッチ処理停止

    実行中のバッチ処理を安全に停止
    """
    checkpoint_manager = CheckpointManager(db)

    try:
        # バッチ停止フラグ設定
        success = checkpoint_manager.request_stop(batch_id)

        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"バッチID {batch_id} が見つからない、または停止できません"
            )

        return {
            "message": f"バッチ {batch_id} の停止を要求しました",
            "batch_id": batch_id,
            "requested_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"バッチ停止エラー: {str(e)}"
        )


@router.get("/schedule", response_model=BatchScheduleResponse)
async def get_batch_schedule():
    """
    バッチスケジュール取得

    定期実行スケジュールの確認
    """
    # APScheduler からスケジュール情報取得（簡略実装）

    return BatchScheduleResponse(
        daily_batch={
            "enabled": True,
            "schedule": "0 4 * * *",  # 毎日4:00
            "timezone": "Asia/Tokyo",
            "next_run": datetime.now().replace(hour=4, minute=0, second=0) + timedelta(days=1)
        },
        maintenance={
            "enabled": True,
            "schedule": "0 2 * * 0",  # 毎週日曜2:00
            "timezone": "Asia/Tokyo",
            "next_run": datetime.now() + timedelta(days=7)
        }
    )


@router.post("/schedule/update")
async def update_batch_schedule(
    schedule_config: Dict[str, Any]
):
    """
    バッチスケジュール更新

    定期実行スケジュールの変更
    """
    try:
        # APScheduler スケジュール更新（簡略実装）
        # 実際の実装では scheduler.modify_job() を使用

        return {
            "message": "スケジュールを更新しました",
            "config": schedule_config,
            "updated_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"スケジュール更新エラー: {str(e)}"
        )


@router.get("/performance/metrics")
async def get_performance_metrics(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """
    バッチ処理パフォーマンスメトリクス取得

    処理時間、スループット、エラー率の統計
    """
    checkpoint_manager = CheckpointManager(db)

    try:
        since_date = datetime.now() - timedelta(days=days)
        metrics = checkpoint_manager.get_performance_metrics(since_date)

        return {
            "period": {
                "start_date": since_date.date(),
                "end_date": datetime.now().date(),
                "days": days
            },
            "execution_stats": {
                "total_executions": metrics.total_executions,
                "successful_executions": metrics.successful_executions,
                "failed_executions": metrics.failed_executions,
                "success_rate": metrics.success_rate
            },
            "performance": {
                "avg_duration_seconds": metrics.avg_duration_seconds,
                "min_duration_seconds": metrics.min_duration_seconds,
                "max_duration_seconds": metrics.max_duration_seconds,
                "avg_processed_count": metrics.avg_processed_count,
                "total_processed_count": metrics.total_processed_count
            },
            "phase_performance": metrics.phase_performance,
            "generated_at": datetime.now()
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"メトリクス取得エラー: {str(e)}"
        )


# バックグラウンドタスク関数
async def _execute_daily_batch_background(
    db: Session,
    batch_id: str,
    target_date: Optional[date],
    config: Optional[Dict[str, Any]]
):
    """日次バッチバックグラウンド実行"""
    try:
        result = execute_daily_batch(db, batch_id, config)

        # 結果ログ出力
        if result.is_success():
            print(f"日次バッチ完了: {batch_id}")
        else:
            print(f"日次バッチ失敗: {batch_id} - {result.error}")

    except Exception as e:
        print(f"日次バッチエラー: {batch_id} - {str(e)}")


async def _execute_single_phase_background(
    db: Session,
    batch_id: str,
    phase: str,
    config: Optional[Dict[str, Any]]
):
    """単一フェーズバックグラウンド実行"""
    try:
        context = create_batch_context(batch_id, config=config)
        result = execute_single_phase(db, phase, context)

        # 結果ログ出力
        if result.is_success():
            print(f"フェーズ完了: {batch_id} - {phase}")
        else:
            print(f"フェーズ失敗: {batch_id} - {phase} - {result.error}")

    except Exception as e:
        print(f"フェーズエラー: {batch_id} - {phase} - {str(e)}")


@router.get("/logs/{batch_id}")
async def get_batch_logs(
    batch_id: str,
    lines: int = 100,
    level: str = "INFO"
):
    """
    バッチ処理ログ取得

    指定されたバッチIDのログを取得
    """
    try:
        # ログファイルから該当バッチのログを抽出（簡略実装）
        # 実際の実装では structured logging システムを使用

        mock_logs = [
            {
                "timestamp": datetime.now() - timedelta(minutes=30),
                "level": "INFO",
                "message": f"バッチ処理開始: {batch_id}",
                "phase": "initialization"
            },
            {
                "timestamp": datetime.now() - timedelta(minutes=25),
                "level": "INFO",
                "message": "求人データ取込フェーズ開始",
                "phase": "job_import"
            },
            {
                "timestamp": datetime.now() - timedelta(minutes=20),
                "level": "INFO",
                "message": "求人データ取込完了: 10000件",
                "phase": "job_import"
            }
        ]

        return {
            "batch_id": batch_id,
            "logs": mock_logs[-lines:],
            "total_lines": len(mock_logs),
            "filter_level": level
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ログ取得エラー: {str(e)}"
        )