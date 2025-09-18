"""
チェックポイント管理システム
バッチ処理の状態管理・復旧機能
"""

import logging
import json
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, DateTime, Text, Boolean, Integer, create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from enum import Enum

logger = logging.getLogger(__name__)

# チェックポイント用テーブル定義
CheckpointBase = declarative_base()

class BatchPhaseStatus(Enum):
    """バッチフェーズステータス"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RECOVERING = "recovering"

class BatchExecutionCheckpoint(CheckpointBase):
    """バッチ実行チェックポイント"""
    __tablename__ = "batch_execution_checkpoints"

    checkpoint_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    execution_date = Column(DateTime(timezone=True), nullable=False, index=True)
    batch_type = Column(String(50), nullable=False, default='daily_matching')

    # フェーズ管理
    current_phase = Column(String(50), nullable=False)
    phase_status = Column(String(20), nullable=False)
    completed_phases = Column(JSONB, default=list)
    failed_phases = Column(JSONB, default=list)

    # 実行情報
    total_phases = Column(Integer, default=5)
    start_time = Column(DateTime(timezone=True), server_default=func.now())
    last_update_time = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    estimated_completion_time = Column(DateTime(timezone=True))

    # データ状況
    processed_jobs_count = Column(Integer, default=0)
    processed_users_count = Column(Integer, default=0)
    generated_emails_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)

    # メタデータ
    execution_metadata = Column(JSONB, default=dict)
    error_details = Column(JSONB, default=list)
    performance_metrics = Column(JSONB, default=dict)

    # 復旧情報
    recovery_data = Column(JSONB, default=dict)
    can_resume = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class CheckpointManager:
    """チェックポイント管理クラス"""

    # フェーズ定義
    BATCH_PHASES = {
        'phase_1_data_import': {
            'name': '求人データ取込',
            'estimated_duration': 1800,  # 30分
            'dependencies': [],
            'critical': True
        },
        'phase_2_score_calculation': {
            'name': 'スコア計算',
            'estimated_duration': 2700,  # 45分
            'dependencies': ['phase_1_data_import'],
            'critical': True
        },
        'phase_3_profile_update': {
            'name': 'プロファイル更新',
            'estimated_duration': 900,   # 15分
            'dependencies': ['phase_1_data_import'],
            'critical': False
        },
        'phase_4_matching': {
            'name': 'マッチング処理',
            'estimated_duration': 2700,  # 45分
            'dependencies': ['phase_2_score_calculation', 'phase_3_profile_update'],
            'critical': True
        },
        'phase_5_email_delivery': {
            'name': 'メール生成・配信',
            'estimated_duration': 1800,  # 30分
            'dependencies': ['phase_4_matching'],
            'critical': True
        }
    }

    def __init__(self, db: Session):
        self.db = db
        self.current_checkpoint: Optional[BatchExecutionCheckpoint] = None

    def create_checkpoint(
        self,
        execution_date: datetime,
        batch_type: str = 'daily_matching'
    ) -> BatchExecutionCheckpoint:
        """新規チェックポイント作成"""
        try:
            # 既存の未完了チェックポイントがあるかチェック
            existing = self.db.query(BatchExecutionCheckpoint).filter(
                BatchExecutionCheckpoint.execution_date == execution_date.date(),
                BatchExecutionCheckpoint.batch_type == batch_type,
                BatchExecutionCheckpoint.phase_status.in_([
                    BatchPhaseStatus.PENDING.value,
                    BatchPhaseStatus.RUNNING.value,
                    BatchPhaseStatus.RECOVERING.value
                ])
            ).first()

            if existing:
                logger.info(f"既存のチェックポイントを使用: {existing.checkpoint_id}")
                self.current_checkpoint = existing
                return existing

            # 新規作成
            checkpoint = BatchExecutionCheckpoint(
                execution_date=execution_date,
                batch_type=batch_type,
                current_phase='phase_1_data_import',
                phase_status=BatchPhaseStatus.PENDING.value,
                completed_phases=[],
                failed_phases=[],
                total_phases=len(self.BATCH_PHASES),
                execution_metadata={
                    'created_by': 'daily_batch_processor',
                    'execution_plan': self.BATCH_PHASES
                },
                estimated_completion_time=self._calculate_estimated_completion(execution_date)
            )

            self.db.add(checkpoint)
            self.db.commit()
            self.db.refresh(checkpoint)

            self.current_checkpoint = checkpoint
            logger.info(f"新規チェックポイント作成: {checkpoint.checkpoint_id}")
            return checkpoint

        except Exception as e:
            logger.error(f"チェックポイント作成エラー: {e}")
            self.db.rollback()
            raise

    def start_phase(self, phase_name: str, metadata: Optional[Dict] = None) -> bool:
        """フェーズ開始"""
        try:
            if not self.current_checkpoint:
                raise ValueError("アクティブなチェックポイントがありません")

            # フェーズ依存関係チェック
            if not self._check_phase_dependencies(phase_name):
                logger.error(f"フェーズ依存関係未充足: {phase_name}")
                return False

            # チェックポイント更新
            self.current_checkpoint.current_phase = phase_name
            self.current_checkpoint.phase_status = BatchPhaseStatus.RUNNING.value
            self.current_checkpoint.last_update_time = datetime.utcnow()

            # メタデータ更新
            if metadata:
                current_meta = self.current_checkpoint.execution_metadata or {}
                current_meta[f'{phase_name}_start'] = {
                    'timestamp': datetime.utcnow().isoformat(),
                    'metadata': metadata
                }
                self.current_checkpoint.execution_metadata = current_meta

            self.db.commit()
            logger.info(f"フェーズ開始: {phase_name}")
            return True

        except Exception as e:
            logger.error(f"フェーズ開始エラー ({phase_name}): {e}")
            self.db.rollback()
            return False

    def complete_phase(
        self,
        phase_name: str,
        results: Optional[Dict] = None,
        metrics: Optional[Dict] = None
    ) -> bool:
        """フェーズ完了"""
        try:
            if not self.current_checkpoint:
                raise ValueError("アクティブなチェックポイントがありません")

            # 完了フェーズリストに追加
            completed_phases = self.current_checkpoint.completed_phases or []
            if phase_name not in completed_phases:
                completed_phases.append(phase_name)
                self.current_checkpoint.completed_phases = completed_phases

            # ステータス更新
            self.current_checkpoint.phase_status = BatchPhaseStatus.COMPLETED.value
            self.current_checkpoint.last_update_time = datetime.utcnow()

            # 結果とメトリクス保存
            if results or metrics:
                current_meta = self.current_checkpoint.execution_metadata or {}
                current_meta[f'{phase_name}_completion'] = {
                    'timestamp': datetime.utcnow().isoformat(),
                    'results': results or {},
                    'metrics': metrics or {}
                }
                self.current_checkpoint.execution_metadata = current_meta

            # パフォーマンスメトリクス更新
            if metrics:
                current_metrics = self.current_checkpoint.performance_metrics or {}
                current_metrics[phase_name] = metrics
                self.current_checkpoint.performance_metrics = current_metrics

            # 全フェーズ完了チェック
            if len(completed_phases) >= len(self.BATCH_PHASES):
                self._mark_batch_completed()

            self.db.commit()
            logger.info(f"フェーズ完了: {phase_name}")
            return True

        except Exception as e:
            logger.error(f"フェーズ完了エラー ({phase_name}): {e}")
            self.db.rollback()
            return False

    def fail_phase(
        self,
        phase_name: str,
        error: Exception,
        recovery_data: Optional[Dict] = None
    ) -> bool:
        """フェーズ失敗処理"""
        try:
            if not self.current_checkpoint:
                raise ValueError("アクティブなチェックポイントがありません")

            # 失敗フェーズリストに追加
            failed_phases = self.current_checkpoint.failed_phases or []
            if phase_name not in failed_phases:
                failed_phases.append(phase_name)
                self.current_checkpoint.failed_phases = failed_phases

            # ステータス更新
            self.current_checkpoint.phase_status = BatchPhaseStatus.FAILED.value
            self.current_checkpoint.last_update_time = datetime.utcnow()
            self.current_checkpoint.error_count += 1

            # エラー詳細記録
            error_details = self.current_checkpoint.error_details or []
            error_details.append({
                'phase': phase_name,
                'timestamp': datetime.utcnow().isoformat(),
                'error_type': type(error).__name__,
                'error_message': str(error),
                'recovery_possible': recovery_data is not None
            })
            self.current_checkpoint.error_details = error_details

            # 復旧データ保存
            if recovery_data:
                current_recovery = self.current_checkpoint.recovery_data or {}
                current_recovery[phase_name] = recovery_data
                self.current_checkpoint.recovery_data = current_recovery

            # クリティカルフェーズの失敗時は復旧不可能とマーク
            phase_config = self.BATCH_PHASES.get(phase_name, {})
            if phase_config.get('critical', False):
                self.current_checkpoint.can_resume = False

            self.db.commit()
            logger.error(f"フェーズ失敗: {phase_name} - {error}")
            return True

        except Exception as e:
            logger.error(f"フェーズ失敗処理エラー ({phase_name}): {e}")
            self.db.rollback()
            return False

    def get_recovery_checkpoint(self, execution_date: datetime) -> Optional[BatchExecutionCheckpoint]:
        """復旧用チェックポイント取得"""
        try:
            checkpoint = self.db.query(BatchExecutionCheckpoint).filter(
                BatchExecutionCheckpoint.execution_date == execution_date.date(),
                BatchExecutionCheckpoint.phase_status == BatchPhaseStatus.FAILED.value,
                BatchExecutionCheckpoint.can_resume == True
            ).first()

            if checkpoint:
                logger.info(f"復旧用チェックポイント取得: {checkpoint.checkpoint_id}")
                self.current_checkpoint = checkpoint
                return checkpoint

            return None

        except Exception as e:
            logger.error(f"復旧チェックポイント取得エラー: {e}")
            return None

    def resume_from_checkpoint(self, checkpoint: BatchExecutionCheckpoint) -> str:
        """チェックポイントからの復旧"""
        try:
            self.current_checkpoint = checkpoint

            # 失敗したフェーズを特定
            failed_phases = checkpoint.failed_phases or []
            completed_phases = checkpoint.completed_phases or []

            # 次に実行すべきフェーズを決定
            for phase_name in self.BATCH_PHASES.keys():
                if phase_name not in completed_phases and phase_name not in failed_phases:
                    # 依存関係チェック
                    if self._check_phase_dependencies(phase_name):
                        checkpoint.phase_status = BatchPhaseStatus.RECOVERING.value
                        checkpoint.current_phase = phase_name
                        self.db.commit()
                        logger.info(f"復旧開始フェーズ: {phase_name}")
                        return phase_name

            # 失敗したフェーズから再開
            if failed_phases:
                retry_phase = failed_phases[-1]  # 最後に失敗したフェーズ
                checkpoint.phase_status = BatchPhaseStatus.RECOVERING.value
                checkpoint.current_phase = retry_phase
                # 失敗リストから除去（リトライのため）
                updated_failed = [p for p in failed_phases if p != retry_phase]
                checkpoint.failed_phases = updated_failed
                self.db.commit()
                logger.info(f"失敗フェーズ再試行: {retry_phase}")
                return retry_phase

            logger.warning("復旧可能なフェーズが見つかりません")
            return ""

        except Exception as e:
            logger.error(f"チェックポイント復旧エラー: {e}")
            return ""

    def update_progress(
        self,
        processed_jobs: int = 0,
        processed_users: int = 0,
        generated_emails: int = 0,
        custom_metrics: Optional[Dict] = None
    ):
        """進捗更新"""
        try:
            if not self.current_checkpoint:
                return

            if processed_jobs > 0:
                self.current_checkpoint.processed_jobs_count += processed_jobs
            if processed_users > 0:
                self.current_checkpoint.processed_users_count += processed_users
            if generated_emails > 0:
                self.current_checkpoint.generated_emails_count += generated_emails

            self.current_checkpoint.last_update_time = datetime.utcnow()

            # カスタムメトリクス更新
            if custom_metrics:
                current_metrics = self.current_checkpoint.performance_metrics or {}
                phase_metrics = current_metrics.get(self.current_checkpoint.current_phase, {})
                phase_metrics.update(custom_metrics)
                current_metrics[self.current_checkpoint.current_phase] = phase_metrics
                self.current_checkpoint.performance_metrics = current_metrics

            self.db.commit()

        except Exception as e:
            logger.error(f"進捗更新エラー: {e}")

    def get_execution_status(self) -> Dict:
        """実行状況取得"""
        try:
            if not self.current_checkpoint:
                return {}

            completed_count = len(self.current_checkpoint.completed_phases or [])
            progress_percentage = (completed_count / self.current_checkpoint.total_phases) * 100

            return {
                'checkpoint_id': str(self.current_checkpoint.checkpoint_id),
                'execution_date': self.current_checkpoint.execution_date.isoformat(),
                'current_phase': self.current_checkpoint.current_phase,
                'phase_status': self.current_checkpoint.phase_status,
                'progress_percentage': round(progress_percentage, 2),
                'completed_phases': self.current_checkpoint.completed_phases or [],
                'failed_phases': self.current_checkpoint.failed_phases or [],
                'processed_jobs': self.current_checkpoint.processed_jobs_count,
                'processed_users': self.current_checkpoint.processed_users_count,
                'generated_emails': self.current_checkpoint.generated_emails_count,
                'error_count': self.current_checkpoint.error_count,
                'start_time': self.current_checkpoint.start_time.isoformat(),
                'last_update': self.current_checkpoint.last_update_time.isoformat(),
                'estimated_completion': self.current_checkpoint.estimated_completion_time.isoformat() if self.current_checkpoint.estimated_completion_time else None,
                'can_resume': self.current_checkpoint.can_resume
            }

        except Exception as e:
            logger.error(f"実行状況取得エラー: {e}")
            return {}

    def _check_phase_dependencies(self, phase_name: str) -> bool:
        """フェーズ依存関係チェック"""
        if not self.current_checkpoint:
            return False

        phase_config = self.BATCH_PHASES.get(phase_name, {})
        dependencies = phase_config.get('dependencies', [])

        if not dependencies:
            return True

        completed_phases = set(self.current_checkpoint.completed_phases or [])
        return all(dep in completed_phases for dep in dependencies)

    def _calculate_estimated_completion(self, start_time: datetime) -> datetime:
        """完了予想時刻計算"""
        total_duration = sum(
            phase['estimated_duration'] for phase in self.BATCH_PHASES.values()
        )
        return start_time + timedelta(seconds=total_duration)

    def _mark_batch_completed(self):
        """バッチ完了マーク"""
        if self.current_checkpoint:
            self.current_checkpoint.phase_status = BatchPhaseStatus.COMPLETED.value
            self.current_checkpoint.last_update_time = datetime.utcnow()

            # 完了メタデータ追加
            current_meta = self.current_checkpoint.execution_metadata or {}
            current_meta['batch_completion'] = {
                'timestamp': datetime.utcnow().isoformat(),
                'total_execution_time': (
                    datetime.utcnow() - self.current_checkpoint.start_time
                ).total_seconds()
            }
            self.current_checkpoint.execution_metadata = current_meta

    def cleanup_old_checkpoints(self, retention_days: int = 30):
        """古いチェックポイントのクリーンアップ"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

            deleted_count = self.db.query(BatchExecutionCheckpoint).filter(
                BatchExecutionCheckpoint.created_at < cutoff_date,
                BatchExecutionCheckpoint.phase_status.in_([
                    BatchPhaseStatus.COMPLETED.value,
                    BatchPhaseStatus.FAILED.value
                ])
            ).delete()

            self.db.commit()
            logger.info(f"古いチェックポイント削除: {deleted_count}件")

        except Exception as e:
            logger.error(f"チェックポイントクリーンアップエラー: {e}")
            self.db.rollback()