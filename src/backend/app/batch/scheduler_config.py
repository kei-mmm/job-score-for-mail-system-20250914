"""
APScheduler設定とバッチスケジューラー
日次バッチ処理のスケジュール管理
"""

import logging
import os
from typing import Optional, Dict, Any
from datetime import datetime, time
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR, EVENT_JOB_MISSED
import pytz
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from .daily_batch_main import DailyBatchProcessor

logger = logging.getLogger(__name__)

class BatchScheduler:
    """バッチスケジューラークラス"""

    def __init__(self, mode: str = 'blocking'):
        """
        Args:
            mode: 'blocking' or 'background'
        """
        self.mode = mode
        self.scheduler = None
        self.db_engine = None
        self.SessionLocal = None
        self._setup_database()
        self._setup_scheduler()

    def _setup_database(self):
        """データベース接続設定"""
        try:
            # メインDBとは別のコネクションプール（バッチ専用）
            database_url = settings.DATABASE_URL
            if database_url.startswith('sqlite'):
                # SQLiteの場合の調整
                self.db_engine = create_engine(
                    database_url,
                    pool_pre_ping=True,
                    echo=False
                )
            else:
                # PostgreSQLの場合
                self.db_engine = create_engine(
                    database_url,
                    pool_size=10,
                    max_overflow=20,
                    pool_pre_ping=True,
                    pool_recycle=3600,
                    echo=False
                )

            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.db_engine
            )

            logger.info("バッチ処理用データベース接続設定完了")

        except Exception as e:
            logger.error(f"データベース設定エラー: {e}")
            raise

    def _setup_scheduler(self):
        """スケジューラー設定"""
        try:
            # ジョブストア設定（PostgreSQL使用）
            jobstores = {
                'default': SQLAlchemyJobStore(
                    engine=self.db_engine,
                    tablename='apscheduler_jobs'
                )
            }

            # エグゼキューター設定
            executors = {
                'default': ThreadPoolExecutor(
                    max_workers=int(os.getenv('BATCH_MAX_WORKERS', '5'))
                )
            }

            # ジョブのデフォルト設定
            job_defaults = {
                'coalesce': True,         # 同じジョブが重複実行されるのを防ぐ
                'max_instances': 1,       # 同時実行インスタンス数制限
                'misfire_grace_time': 300, # 5分の遅延許容
                'replace_existing': True
            }

            # スケジューラー初期化
            if self.mode == 'blocking':
                self.scheduler = BlockingScheduler(
                    jobstores=jobstores,
                    executors=executors,
                    job_defaults=job_defaults,
                    timezone=pytz.timezone('Asia/Tokyo')
                )
            else:
                self.scheduler = BackgroundScheduler(
                    jobstores=jobstores,
                    executors=executors,
                    job_defaults=job_defaults,
                    timezone=pytz.timezone('Asia/Tokyo')
                )

            # イベントリスナー追加
            self.scheduler.add_listener(
                self._job_executed_listener,
                EVENT_JOB_EXECUTED
            )
            self.scheduler.add_listener(
                self._job_error_listener,
                EVENT_JOB_ERROR
            )
            self.scheduler.add_listener(
                self._job_missed_listener,
                EVENT_JOB_MISSED
            )

            logger.info(f"APScheduler設定完了: {self.mode}モード")

        except Exception as e:
            logger.error(f"スケジューラー設定エラー: {e}")
            raise

    def schedule_daily_batch(
        self,
        hour: int = 1,
        minute: int = 0,
        job_id: str = 'daily_matching_batch'
    ):
        """日次バッチのスケジュール登録"""
        try:
            # 既存ジョブの削除
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)

            # 日次バッチジョブ追加
            self.scheduler.add_job(
                func=self._execute_daily_batch,
                trigger='cron',
                hour=hour,
                minute=minute,
                id=job_id,
                name='日次求人マッチング・メール配信バッチ',
                replace_existing=True,
                kwargs={
                    'execution_date': None  # 実行時に自動設定
                }
            )

            logger.info(f"日次バッチスケジュール登録完了: 毎日 {hour:02d}:{minute:02d}")

        except Exception as e:
            logger.error(f"日次バッチスケジュール登録エラー: {e}")
            raise

    def schedule_recovery_check(
        self,
        interval_minutes: int = 30,
        job_id: str = 'recovery_check'
    ):
        """復旧チェックのスケジュール登録"""
        try:
            # 既存ジョブの削除
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)

            # 復旧チェックジョブ追加
            self.scheduler.add_job(
                func=self._check_and_recover,
                trigger='interval',
                minutes=interval_minutes,
                id=job_id,
                name='バッチ処理復旧チェック',
                replace_existing=True,
                start_date=datetime.now()
            )

            logger.info(f"復旧チェックスケジュール登録完了: {interval_minutes}分間隔")

        except Exception as e:
            logger.error(f"復旧チェックスケジュール登録エラー: {e}")

    def execute_batch_now(self, execution_date: Optional[datetime] = None):
        """バッチ処理の即座実行"""
        try:
            if execution_date is None:
                execution_date = datetime.now()

            logger.info(f"バッチ処理即座実行開始: {execution_date}")
            self._execute_daily_batch(execution_date)

        except Exception as e:
            logger.error(f"バッチ処理即座実行エラー: {e}")
            raise

    def _execute_daily_batch(self, execution_date: Optional[datetime] = None):
        """日次バッチ実行"""
        db = None
        try:
            if execution_date is None:
                execution_date = datetime.now()

            logger.info(f"日次バッチ実行開始: {execution_date}")

            # データベースセッション作成
            db = self.SessionLocal()

            # バッチプロセッサー初期化・実行
            processor = DailyBatchProcessor(db)
            success = processor.execute_daily_batch(execution_date)

            if success:
                logger.info(f"日次バッチ実行完了: {execution_date}")
            else:
                logger.error(f"日次バッチ実行失敗: {execution_date}")
                raise Exception("Daily batch execution failed")

        except Exception as e:
            logger.error(f"日次バッチ実行中にエラーが発生: {e}")
            raise

        finally:
            if db:
                db.close()

    def _check_and_recover(self):
        """失敗バッチの復旧チェック"""
        db = None
        try:
            logger.info("復旧チェック開始")

            # データベースセッション作成
            db = self.SessionLocal()

            # バッチプロセッサー初期化
            processor = DailyBatchProcessor(db)

            # 昨日と今日の失敗バッチをチェック
            today = datetime.now().date()
            yesterday = today - timedelta(days=1)

            for check_date in [yesterday, today]:
                check_datetime = datetime.combine(check_date, time(1, 0))
                recovered = processor.attempt_recovery(check_datetime)

                if recovered:
                    logger.info(f"バッチ復旧成功: {check_date}")

        except Exception as e:
            logger.error(f"復旧チェックエラー: {e}")

        finally:
            if db:
                db.close()

    def _job_executed_listener(self, event):
        """ジョブ実行完了イベントリスナー"""
        logger.info(f"ジョブ実行完了: {event.job_id} (実行時間: {event.scheduled_run_time})")

    def _job_error_listener(self, event):
        """ジョブエラーイベントリスナー"""
        logger.error(
            f"ジョブエラー: {event.job_id} "
            f"(実行時間: {event.scheduled_run_time}) "
            f"エラー: {event.exception}"
        )

        # エラー通知（Slack、メールなど）
        self._send_error_notification(event)

    def _job_missed_listener(self, event):
        """ジョブ実行漏れイベントリスナー"""
        logger.warning(f"ジョブ実行漏れ: {event.job_id} (予定時刻: {event.scheduled_run_time})")

    def _send_error_notification(self, event):
        """エラー通知送信"""
        try:
            # TODO: Slack通知、メール通知などの実装
            error_message = f"""
            バッチ処理エラーが発生しました

            ジョブID: {event.job_id}
            実行予定時刻: {event.scheduled_run_time}
            エラー内容: {event.exception}
            発生時刻: {datetime.now()}
            """

            logger.error(f"エラー通知: {error_message}")

            # 環境変数でSlack webhookが設定されていれば送信
            slack_webhook = os.getenv('SLACK_WEBHOOK_URL')
            if slack_webhook:
                self._send_slack_notification(slack_webhook, error_message)

        except Exception as e:
            logger.error(f"エラー通知送信失敗: {e}")

    def _send_slack_notification(self, webhook_url: str, message: str):
        """Slack通知送信"""
        try:
            import requests

            payload = {
                'text': f'🚨 バッチ処理エラー\n```{message}```',
                'username': 'BatchScheduler',
                'icon_emoji': ':warning:'
            }

            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()

            logger.info("Slack通知送信完了")

        except Exception as e:
            logger.error(f"Slack通知送信エラー: {e}")

    def start(self):
        """スケジューラー開始"""
        try:
            if not self.scheduler:
                raise ValueError("スケジューラーが初期化されていません")

            logger.info("バッチスケジューラー開始")
            self.scheduler.start()

        except Exception as e:
            logger.error(f"スケジューラー開始エラー: {e}")
            raise

    def shutdown(self, wait: bool = True):
        """スケジューラー停止"""
        try:
            if self.scheduler and self.scheduler.running:
                logger.info("バッチスケジューラー停止中...")
                self.scheduler.shutdown(wait=wait)
                logger.info("バッチスケジューラー停止完了")

        except Exception as e:
            logger.error(f"スケジューラー停止エラー: {e}")

    def get_job_status(self) -> Dict[str, Any]:
        """ジョブ状況取得"""
        try:
            if not self.scheduler:
                return {}

            jobs = []
            for job in self.scheduler.get_jobs():
                jobs.append({
                    'id': job.id,
                    'name': job.name,
                    'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None,
                    'trigger': str(job.trigger),
                    'func': f"{job.func.__module__}.{job.func.__name__}",
                    'kwargs': job.kwargs
                })

            return {
                'scheduler_running': self.scheduler.running,
                'scheduler_state': str(self.scheduler.state),
                'jobs': jobs,
                'total_jobs': len(jobs)
            }

        except Exception as e:
            logger.error(f"ジョブ状況取得エラー: {e}")
            return {}

# スケジューラーインスタンス（シングルトン）
_scheduler_instance: Optional[BatchScheduler] = None

def get_scheduler(mode: str = 'blocking') -> BatchScheduler:
    """スケジューラーインスタンス取得"""
    global _scheduler_instance

    if _scheduler_instance is None:
        _scheduler_instance = BatchScheduler(mode=mode)

    return _scheduler_instance

def cleanup_scheduler():
    """スケジューラークリーンアップ"""
    global _scheduler_instance

    if _scheduler_instance:
        _scheduler_instance.shutdown()
        _scheduler_instance = None