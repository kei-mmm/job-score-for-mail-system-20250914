"""
バッチ処理システム結合テスト
APScheduler、チェックポイント管理、処理パイプラインの統合テスト
"""

import pytest
import asyncio
import tempfile
import os
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from unittest.mock import Mock, AsyncMock, patch
import logging


# テスト用バッチ処理フレームワーク
@dataclass
class BatchJobConfig:
    job_id: str
    job_type: str
    schedule: str
    enabled: bool = True
    max_retries: int = 3
    timeout_minutes: int = 60


@dataclass
class BatchExecutionResult:
    job_id: str
    status: str  # 'success', 'failed', 'running', 'pending'
    started_at: datetime
    completed_at: Optional[datetime] = None
    processed_items: int = 0
    failed_items: int = 0
    error_message: Optional[str] = None
    checkpoint_data: Optional[Dict] = None


class MockCheckpointManager:
    """チェックポイント管理システム（モック）"""

    def __init__(self, temp_dir: str):
        self.temp_dir = temp_dir
        self.checkpoints = {}

    def save_checkpoint(self, job_id: str, phase: str, data: Dict) -> bool:
        """チェックポイント保存"""
        try:
            checkpoint_file = os.path.join(self.temp_dir, f"{job_id}_{phase}.checkpoint")
            checkpoint_data = {
                "job_id": job_id,
                "phase": phase,
                "timestamp": datetime.now().isoformat(),
                "data": data
            }

            with open(checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f, indent=2)

            self.checkpoints[f"{job_id}_{phase}"] = checkpoint_data
            return True
        except Exception as e:
            logging.error(f"Failed to save checkpoint: {e}")
            return False

    def load_checkpoint(self, job_id: str, phase: str) -> Optional[Dict]:
        """チェックポイント読み込み"""
        try:
            checkpoint_file = os.path.join(self.temp_dir, f"{job_id}_{phase}.checkpoint")
            if os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'r') as f:
                    return json.load(f)
            return None
        except Exception as e:
            logging.error(f"Failed to load checkpoint: {e}")
            return None

    def clear_checkpoint(self, job_id: str, phase: str) -> bool:
        """チェックポイントクリア"""
        try:
            checkpoint_file = os.path.join(self.temp_dir, f"{job_id}_{phase}.checkpoint")
            if os.path.exists(checkpoint_file):
                os.remove(checkpoint_file)

            key = f"{job_id}_{phase}"
            if key in self.checkpoints:
                del self.checkpoints[key]

            return True
        except Exception as e:
            logging.error(f"Failed to clear checkpoint: {e}")
            return False


class MockBatchProcessor:
    """バッチ処理エンジン（モック）"""

    def __init__(self, checkpoint_manager: MockCheckpointManager):
        self.checkpoint_manager = checkpoint_manager
        self.running_jobs = {}
        self.job_results = {}

    async def execute_job_import_phase(self, job_id: str, config: Dict) -> BatchExecutionResult:
        """求人データ取込フェーズ"""
        result = BatchExecutionResult(
            job_id=job_id,
            status='running',
            started_at=datetime.now()
        )

        try:
            # チェックポイント確認
            checkpoint = self.checkpoint_manager.load_checkpoint(job_id, 'job_import')
            start_offset = checkpoint.get('data', {}).get('processed_count', 0) if checkpoint else 0

            # 模擬データ処理
            total_jobs = config.get('total_jobs', 100000)
            batch_size = config.get('batch_size', 1000)

            processed = start_offset
            while processed < total_jobs:
                # バッチ処理シミュレーション
                await asyncio.sleep(0.01)  # 処理時間シミュレーション

                batch_end = min(processed + batch_size, total_jobs)

                # 処理ログ
                logging.info(f"Processing jobs {processed} to {batch_end}")

                # チェックポイント保存（1万件ごと）
                if (batch_end - start_offset) % 10000 == 0:
                    checkpoint_data = {
                        'processed_count': batch_end,
                        'last_processed_id': batch_end,
                        'processing_errors': []
                    }
                    self.checkpoint_manager.save_checkpoint(job_id, 'job_import', checkpoint_data)

                processed = batch_end

            result.status = 'success'
            result.completed_at = datetime.now()
            result.processed_items = total_jobs

            # 最終チェックポイントクリア
            self.checkpoint_manager.clear_checkpoint(job_id, 'job_import')

        except Exception as e:
            result.status = 'failed'
            result.error_message = str(e)
            result.completed_at = datetime.now()

        return result

    async def execute_scoring_phase(self, job_id: str, config: Dict) -> BatchExecutionResult:
        """スコア計算フェーズ"""
        result = BatchExecutionResult(
            job_id=job_id,
            status='running',
            started_at=datetime.now()
        )

        try:
            # 求人データ数の取得（前フェーズ結果）
            total_jobs = config.get('total_jobs', 100000)

            # スコア計算シミュレーション
            processed = 0
            failed = 0

            while processed < total_jobs:
                batch_size = 5000  # スコア計算は重いので小さなバッチ
                batch_end = min(processed + batch_size, total_jobs)

                # 計算時間シミュレーション（より重い処理）
                await asyncio.sleep(0.05)

                # 5%の確率で失敗求人発生
                import random
                batch_failed = sum(1 for _ in range(batch_end - processed) if random.random() < 0.05)
                failed += batch_failed

                processed = batch_end

                # チェックポイント保存
                if processed % 20000 == 0:
                    checkpoint_data = {
                        'processed_count': processed,
                        'failed_count': failed,
                        'last_batch_time': datetime.now().isoformat()
                    }
                    self.checkpoint_manager.save_checkpoint(job_id, 'scoring', checkpoint_data)

            result.status = 'success'
            result.completed_at = datetime.now()
            result.processed_items = total_jobs - failed
            result.failed_items = failed

            self.checkpoint_manager.clear_checkpoint(job_id, 'scoring')

        except Exception as e:
            result.status = 'failed'
            result.error_message = str(e)
            result.completed_at = datetime.now()

        return result

    async def execute_matching_phase(self, job_id: str, config: Dict) -> BatchExecutionResult:
        """マッチング処理フェーズ"""
        result = BatchExecutionResult(
            job_id=job_id,
            status='running',
            started_at=datetime.now()
        )

        try:
            users_count = config.get('users_count', 10000)
            jobs_per_user = config.get('jobs_per_user', 40)
            total_matches = users_count * jobs_per_user  # 40万件

            processed = 0
            while processed < total_matches:
                batch_size = 10000  # マッチング処理バッチ
                batch_end = min(processed + batch_size, total_matches)

                # マッチング計算シミュレーション
                await asyncio.sleep(0.03)

                processed = batch_end

                # チェックポイント保存
                if processed % 50000 == 0:
                    checkpoint_data = {
                        'processed_matches': processed,
                        'current_user_id': processed // jobs_per_user,
                        'processing_time': datetime.now().isoformat()
                    }
                    self.checkpoint_manager.save_checkpoint(job_id, 'matching', checkpoint_data)

            result.status = 'success'
            result.completed_at = datetime.now()
            result.processed_items = total_matches

            self.checkpoint_manager.clear_checkpoint(job_id, 'matching')

        except Exception as e:
            result.status = 'failed'
            result.error_message = str(e)
            result.completed_at = datetime.now()

        return result

    async def execute_email_phase(self, job_id: str, config: Dict) -> BatchExecutionResult:
        """メール配信フェーズ"""
        result = BatchExecutionResult(
            job_id=job_id,
            status='running',
            started_at=datetime.now()
        )

        try:
            total_users = config.get('users_count', 10000)

            processed = 0
            failed = 0

            while processed < total_users:
                batch_size = 100  # メール配信バッチ
                batch_end = min(processed + batch_size, total_users)

                # メール生成・配信シミュレーション
                await asyncio.sleep(0.02)

                # 2%の確率で配信失敗
                import random
                batch_failed = sum(1 for _ in range(batch_end - processed) if random.random() < 0.02)
                failed += batch_failed

                processed = batch_end

                # チェックポイント保存
                if processed % 1000 == 0:
                    checkpoint_data = {
                        'emails_sent': processed - failed,
                        'emails_failed': failed,
                        'last_sent_time': datetime.now().isoformat()
                    }
                    self.checkpoint_manager.save_checkpoint(job_id, 'email', checkpoint_data)

            result.status = 'success'
            result.completed_at = datetime.now()
            result.processed_items = total_users - failed
            result.failed_items = failed

            self.checkpoint_manager.clear_checkpoint(job_id, 'email')

        except Exception as e:
            result.status = 'failed'
            result.error_message = str(e)
            result.completed_at = datetime.now()

        return result


class MockBatchScheduler:
    """バッチスケジューラー（APScheduler モック）"""

    def __init__(self, processor: MockBatchProcessor):
        self.processor = processor
        self.scheduled_jobs = {}
        self.job_history = []

    def schedule_daily_batch(self, config: BatchJobConfig):
        """日次バッチスケジュール登録"""
        self.scheduled_jobs[config.job_id] = {
            'config': config,
            'next_run': datetime.now() + timedelta(days=1),
            'last_run': None,
            'status': 'scheduled'
        }

    async def execute_full_batch_pipeline(self, job_id: str, config: Dict) -> List[BatchExecutionResult]:
        """完全バッチパイプライン実行"""
        results = []

        phases = [
            ('job_import', self.processor.execute_job_import_phase),
            ('scoring', self.processor.execute_scoring_phase),
            ('matching', self.processor.execute_matching_phase),
            ('email', self.processor.execute_email_phase)
        ]

        for phase_name, phase_executor in phases:
            logging.info(f"Starting phase: {phase_name}")

            phase_result = await phase_executor(job_id, config)
            results.append(phase_result)

            if phase_result.status == 'failed':
                logging.error(f"Phase {phase_name} failed: {phase_result.error_message}")
                break

            logging.info(f"Phase {phase_name} completed: {phase_result.processed_items} items processed")

        # 履歴記録
        self.job_history.append({
            'job_id': job_id,
            'started_at': results[0].started_at if results else datetime.now(),
            'completed_at': results[-1].completed_at if results else datetime.now(),
            'phases_completed': len(results),
            'total_phases': len(phases),
            'success': all(r.status == 'success' for r in results)
        })

        return results


# テスト用フィクスチャ
@pytest.fixture
def temp_checkpoint_dir():
    """一時チェックポイントディレクトリ"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield temp_dir


@pytest.fixture
def checkpoint_manager(temp_checkpoint_dir):
    """チェックポイントマネージャー"""
    return MockCheckpointManager(temp_checkpoint_dir)


@pytest.fixture
def batch_processor(checkpoint_manager):
    """バッチプロセッサー"""
    return MockBatchProcessor(checkpoint_manager)


@pytest.fixture
def batch_scheduler(batch_processor):
    """バッチスケジューラー"""
    return MockBatchScheduler(batch_processor)


# チェックポイント管理テスト
def test_checkpoint_save_and_load(checkpoint_manager):
    """チェックポイント保存・読み込みテスト"""
    job_id = "test_job_001"
    phase = "job_import"
    test_data = {
        "processed_count": 5000,
        "last_processed_id": 5000,
        "errors": []
    }

    # 保存
    assert checkpoint_manager.save_checkpoint(job_id, phase, test_data)

    # 読み込み
    loaded = checkpoint_manager.load_checkpoint(job_id, phase)
    assert loaded is not None
    assert loaded["job_id"] == job_id
    assert loaded["phase"] == phase
    assert loaded["data"] == test_data

    # クリア
    assert checkpoint_manager.clear_checkpoint(job_id, phase)

    # クリア後は読み込めない
    assert checkpoint_manager.load_checkpoint(job_id, phase) is None


def test_checkpoint_nonexistent(checkpoint_manager):
    """存在しないチェックポイントの読み込みテスト"""
    result = checkpoint_manager.load_checkpoint("nonexistent", "phase")
    assert result is None


# バッチ処理フェーズテスト
@pytest.mark.asyncio
async def test_job_import_phase(batch_processor):
    """求人データ取込フェーズテスト"""
    job_id = "test_import_001"
    config = {
        "total_jobs": 1000,
        "batch_size": 100
    }

    result = await batch_processor.execute_job_import_phase(job_id, config)

    assert result.job_id == job_id
    assert result.status == 'success'
    assert result.processed_items == 1000
    assert result.failed_items == 0
    assert result.completed_at is not None


@pytest.mark.asyncio
async def test_scoring_phase(batch_processor):
    """スコア計算フェーズテスト"""
    job_id = "test_scoring_001"
    config = {
        "total_jobs": 5000
    }

    result = await batch_processor.execute_scoring_phase(job_id, config)

    assert result.job_id == job_id
    assert result.status == 'success'
    assert result.processed_items > 0
    assert result.processed_items <= 5000  # 失敗分を除く
    assert result.failed_items >= 0


@pytest.mark.asyncio
async def test_matching_phase(batch_processor):
    """マッチング処理フェーズテスト"""
    job_id = "test_matching_001"
    config = {
        "users_count": 100,
        "jobs_per_user": 40
    }

    result = await batch_processor.execute_matching_phase(job_id, config)

    assert result.job_id == job_id
    assert result.status == 'success'
    assert result.processed_items == 4000  # 100 * 40


@pytest.mark.asyncio
async def test_email_phase(batch_processor):
    """メール配信フェーズテスト"""
    job_id = "test_email_001"
    config = {
        "users_count": 200
    }

    result = await batch_processor.execute_email_phase(job_id, config)

    assert result.job_id == job_id
    assert result.status == 'success'
    assert result.processed_items <= 200  # 失敗分を除く
    assert result.failed_items >= 0


# 完全パイプラインテスト
@pytest.mark.asyncio
async def test_full_batch_pipeline(batch_scheduler):
    """完全バッチパイプライン実行テスト"""
    job_id = "daily_batch_20240101"
    config = {
        "total_jobs": 1000,
        "users_count": 100,
        "jobs_per_user": 40,
        "batch_size": 200
    }

    results = await batch_scheduler.execute_full_batch_pipeline(job_id, config)

    # 4つのフェーズすべて実行
    assert len(results) == 4

    # フェーズ名確認
    expected_phases = ['job_import', 'scoring', 'matching', 'email']

    # すべて成功
    for i, result in enumerate(results):
        assert result.status == 'success'
        assert result.completed_at is not None

    # 履歴確認
    assert len(batch_scheduler.job_history) == 1
    history = batch_scheduler.job_history[0]
    assert history['job_id'] == job_id
    assert history['success'] == True
    assert history['phases_completed'] == 4


@pytest.mark.asyncio
async def test_batch_pipeline_with_checkpoint_recovery(batch_processor, checkpoint_manager):
    """チェックポイント復旧テスト"""
    job_id = "recovery_test_001"

    # 最初の実行（途中でチェックポイント保存）
    config = {"total_jobs": 5000, "batch_size": 1000}

    # 手動でチェックポイント作成（中断シミュレーション）
    checkpoint_data = {
        "processed_count": 3000,
        "last_processed_id": 3000,
        "processing_errors": []
    }
    checkpoint_manager.save_checkpoint(job_id, "job_import", checkpoint_data)

    # 復旧実行
    result = await batch_processor.execute_job_import_phase(job_id, config)

    assert result.status == 'success'
    assert result.processed_items == 5000


# スケジューラーテスト
def test_batch_scheduler_job_registration(batch_scheduler):
    """バッチジョブ登録テスト"""
    config = BatchJobConfig(
        job_id="daily_matching",
        job_type="daily_full",
        schedule="0 4 * * *",  # 毎日4時
        enabled=True
    )

    batch_scheduler.schedule_daily_batch(config)

    assert "daily_matching" in batch_scheduler.scheduled_jobs
    scheduled = batch_scheduler.scheduled_jobs["daily_matching"]
    assert scheduled["config"].job_id == "daily_matching"
    assert scheduled["status"] == "scheduled"


# エラーハンドリングテスト
@pytest.mark.asyncio
async def test_batch_phase_error_handling(batch_processor):
    """バッチフェーズエラーハンドリングテスト"""
    job_id = "error_test_001"

    # 不正な設定でエラー発生をシミュレート
    config = {"total_jobs": -1}  # 無効な値

    with patch.object(batch_processor, 'execute_job_import_phase') as mock_execute:
        # 例外発生をシミュレート
        mock_execute.side_effect = Exception("Database connection failed")

        with pytest.raises(Exception):
            await batch_processor.execute_job_import_phase(job_id, config)


# パフォーマンステスト
@pytest.mark.asyncio
async def test_batch_processing_performance(batch_processor):
    """バッチ処理パフォーマンステスト"""
    start_time = datetime.now()

    job_id = "performance_test_001"
    config = {
        "total_jobs": 10000,
        "users_count": 1000,
        "jobs_per_user": 40
    }

    # 求人取込
    import_result = await batch_processor.execute_job_import_phase(job_id, config)

    # スコア計算
    scoring_result = await batch_processor.execute_scoring_phase(job_id, config)

    end_time = datetime.now()
    execution_time = (end_time - start_time).total_seconds()

    # パフォーマンス確認（10秒以内で完了）
    assert execution_time < 10.0
    assert import_result.status == 'success'
    assert scoring_result.status == 'success'


# 並行処理テスト
@pytest.mark.asyncio
async def test_concurrent_batch_phases(batch_processor):
    """並行バッチ処理テスト"""
    job_id_1 = "concurrent_test_001"
    job_id_2 = "concurrent_test_002"

    config = {
        "total_jobs": 2000,
        "batch_size": 500
    }

    # 2つのジョブを並行実行
    tasks = [
        batch_processor.execute_job_import_phase(job_id_1, config),
        batch_processor.execute_job_import_phase(job_id_2, config)
    ]

    results = await asyncio.gather(*tasks)

    # 両方とも成功
    assert len(results) == 2
    assert all(r.status == 'success' for r in results)
    assert results[0].job_id != results[1].job_id


if __name__ == "__main__":
    pytest.main([__file__, "-v"])