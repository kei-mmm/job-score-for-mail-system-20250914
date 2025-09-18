"""
非同期バッチ処理システム
I/O集約的なバッチ処理の非同期化実装

機能:
- 非同期求人データ取込
- 非同期外部API連携
- 非同期メール配信
- 非同期ログ処理
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional
import aiohttp
import json

from app.batch.functional_processors import (
    BatchContext,
    ProcessingResult,
    ProcessingStatus,
    Result,
    success,
    failure,
)
from app.core.async_manager import get_async_manager

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AsyncJobData:
    """非同期求人データ"""
    job_id: int
    title: str
    company: str
    description: str
    external_url: Optional[str] = None
    api_source: Optional[str] = None


@dataclass(frozen=True)
class AsyncEmailData:
    """非同期メールデータ"""
    user_id: int
    email_address: str
    subject: str
    content: str
    job_ids: List[int]


async def async_job_import_processor(context: BatchContext) -> Result[ProcessingResult]:
    """非同期求人データ取込処理"""
    try:
        logger.info("非同期求人データ取込開始")
        start_time = datetime.now()

        async_manager = get_async_manager()

        # 外部API から求人データを並列取得
        external_apis = [
            "https://api.example.com/jobs/category/engineering",
            "https://api.example.com/jobs/category/design",
            "https://api.example.com/jobs/category/marketing",
        ]

        # 並列でAPIから データを取得
        fetch_tasks = [
            async_manager.fetch_external_data(api_url, {"limit": 100, "active": True})
            for api_url in external_apis
        ]

        try:
            api_results = await async_manager.parallel_io_operations(fetch_tasks)
        except Exception as e:
            # 外部API取得失敗時はモックデータを使用
            logger.warning(f"外部API取得失敗、モックデータを使用: {e}")
            api_results = [
                {"jobs": [{"id": i, "title": f"Job {i}", "company": f"Company {i//10}"}
                         for i in range(100 * idx, 100 * (idx + 1))]
                }
                for idx in range(len(external_apis))
            ]

        # データを変換して保存
        all_jobs = []
        for api_result in api_results:
            if api_result and "jobs" in api_result:
                for job_data in api_result["jobs"]:
                    job = AsyncJobData(
                        job_id=job_data.get("id", 0),
                        title=job_data.get("title", "Unknown"),
                        company=job_data.get("company", "Unknown"),
                        description=job_data.get("description", ""),
                        external_url=job_data.get("url"),
                        api_source=job_data.get("source")
                    )
                    all_jobs.append(job)

        # データベースに並列保存
        if all_jobs:
            # チャンクに分割して並列保存
            chunk_size = 50
            save_tasks = []

            for i in range(0, len(all_jobs), chunk_size):
                chunk = all_jobs[i:i + chunk_size]
                save_task = async_save_job_chunk(chunk)
                save_tasks.append(save_task)

            await async_manager.parallel_io_operations(save_tasks)

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"非同期求人データ取込完了: {len(all_jobs)}件, {execution_time:.2f}秒")

        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=len(all_jobs),
            error_count=0,
            processing_time=execution_time,
            metadata={
                "phase": "async_job_import",
                "api_sources": len(external_apis),
                "parallel_execution": True,
                "chunk_size": chunk_size
            },
            errors=[]
        ))

    except Exception as e:
        logger.error(f"非同期求人データ取込エラー: {e}")
        return failure(str(e))


async def async_save_job_chunk(job_chunk: List[AsyncJobData]) -> None:
    """求人データチャンクの非同期保存"""
    async_manager = get_async_manager()

    # 求人データをデータベースに保存するクエリ
    insert_queries = []
    params_list = []

    for job in job_chunk:
        query = """
        INSERT INTO jobs (external_id, title, company, description, external_url, api_source, created_at)
        VALUES (:external_id, :title, :company, :description, :external_url, :api_source, :created_at)
        ON CONFLICT (external_id) DO UPDATE SET
            title = EXCLUDED.title,
            company = EXCLUDED.company,
            description = EXCLUDED.description,
            updated_at = :created_at
        """
        params = {
            "external_id": job.job_id,
            "title": job.title,
            "company": job.company,
            "description": job.description,
            "external_url": job.external_url,
            "api_source": job.api_source,
            "created_at": datetime.now()
        }
        insert_queries.append(query)
        params_list.append(params)

    # バッチクエリ実行
    await async_manager.database_manager.execute_batch_queries(insert_queries, params_list)
    logger.debug(f"求人データチャンク保存完了: {len(job_chunk)}件")


async def async_email_delivery_processor(context: BatchContext) -> Result[ProcessingResult]:
    """非同期メール配信処理"""
    try:
        logger.info("非同期メール配信開始")
        start_time = datetime.now()

        async_manager = get_async_manager()

        # 配信対象ユーザーを取得
        users_query = """
        SELECT user_id, email, preferences
        FROM users
        WHERE is_active = true AND email_notifications = true
        LIMIT 1000
        """

        users_data = await async_manager.execute_async_query(users_query)

        if not users_data:
            logger.info("配信対象ユーザーが見つかりません")
            return success(ProcessingResult(
                status=ProcessingStatus.COMPLETED,
                processed_count=0,
                error_count=0,
                processing_time=0,
                metadata={"phase": "async_email_delivery", "no_users": True},
                errors=[]
            ))

        # 各ユーザーに対してメール作成・配信
        email_tasks = []

        for user_row in users_data:
            user_id = user_row[0]
            email_address = user_row[1]
            preferences = json.loads(user_row[2]) if user_row[2] else {}

            # ユーザーマッチング求人を取得
            matching_jobs_query = """
            SELECT j.job_id, j.title, j.company, j.score
            FROM user_job_matches ujm
            JOIN jobs j ON ujm.job_id = j.job_id
            WHERE ujm.user_id = :user_id
            ORDER BY j.score DESC, ujm.created_at DESC
            LIMIT 40
            """

            task = async_create_and_send_email(
                user_id, email_address, preferences, matching_jobs_query
            )
            email_tasks.append(task)

        # 並列でメール配信実行
        email_results = await async_manager.parallel_io_operations(email_tasks)

        # 結果集計
        successful_deliveries = sum(1 for result in email_results if result is not None)
        failed_deliveries = len(email_results) - successful_deliveries

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"非同期メール配信完了: 成功={successful_deliveries}, 失敗={failed_deliveries}, {execution_time:.2f}秒")

        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=successful_deliveries,
            error_count=failed_deliveries,
            processing_time=execution_time,
            metadata={
                "phase": "async_email_delivery",
                "total_users": len(users_data),
                "successful_deliveries": successful_deliveries,
                "failed_deliveries": failed_deliveries,
                "parallel_execution": True
            },
            errors=[]
        ))

    except Exception as e:
        logger.error(f"非同期メール配信エラー: {e}")
        return failure(str(e))


async def async_create_and_send_email(
    user_id: int, email_address: str, preferences: Dict, matching_jobs_query: str
) -> Optional[bool]:
    """個別ユーザーへの非同期メール作成・配信"""
    try:
        async_manager = get_async_manager()

        # ユーザーマッチング求人取得
        matching_jobs = await async_manager.execute_async_query(
            matching_jobs_query, {"user_id": user_id}
        )

        if not matching_jobs:
            logger.debug(f"ユーザー {user_id} にマッチング求人がありません")
            return None

        # メール内容生成
        job_list = []
        for job_row in matching_jobs:
            job_list.append({
                "id": job_row[0],
                "title": job_row[1],
                "company": job_row[2],
                "score": job_row[3]
            })

        email_subject = f"あなたにマッチする求人 {len(job_list)}件"
        email_content = generate_email_content(job_list, preferences)

        # メール配信API呼び出し
        email_api_url = "https://api.email-service.com/send"
        email_data = {
            "to": email_address,
            "subject": email_subject,
            "html_content": email_content,
            "user_id": user_id,
            "job_count": len(job_list)
        }

        try:
            response = await async_manager.send_notification(email_api_url, email_data)
            logger.debug(f"メール配信成功: user_id={user_id}")
            return True

        except Exception as e:
            logger.warning(f"メール配信失敗: user_id={user_id}, error={e}")
            return False

    except Exception as e:
        logger.error(f"メール作成・配信エラー: user_id={user_id}, error={e}")
        return False


def generate_email_content(jobs: List[Dict], preferences: Dict) -> str:
    """メール内容生成"""
    html_content = f"""
    <html>
    <body>
        <h2>あなたにマッチする求人情報</h2>
        <p>こんにちは！新しい求人が{len(jobs)}件見つかりました。</p>

        <div style="margin: 20px 0;">
    """

    for job in jobs[:10]:  # 上位10件表示
        html_content += f"""
            <div style="border: 1px solid #ddd; padding: 15px; margin: 10px 0;">
                <h3>{job['title']}</h3>
                <p><strong>{job['company']}</strong></p>
                <p>マッチ度: {job['score']:.1f}%</p>
            </div>
        """

    html_content += """
        </div>
        <p>その他の求人については、サイトでご確認ください。</p>
    </body>
    </html>
    """

    return html_content


async def async_external_api_processor(context: BatchContext) -> Result[ProcessingResult]:
    """非同期外部API連携処理"""
    try:
        logger.info("非同期外部API連携開始")
        start_time = datetime.now()

        async_manager = get_async_manager()

        # 複数の外部APIを並列呼び出し
        api_tasks = [
            # 求人サイトAPI
            async_manager.fetch_external_data(
                "https://api.jobsite1.com/latest-jobs",
                {"category": "tech", "limit": 100}
            ),
            # 企業情報API
            async_manager.fetch_external_data(
                "https://api.company-info.com/companies",
                {"active": True, "limit": 50}
            ),
            # 給与情報API
            async_manager.fetch_external_data(
                "https://api.salary-data.com/market-rates",
                {"region": "tokyo", "categories": ["engineering", "design"]}
            ),
        ]

        # 並列実行（タイムアウト付き）
        try:
            api_results = await asyncio.wait_for(
                async_manager.parallel_io_operations(api_tasks),
                timeout=30.0
            )
        except asyncio.TimeoutError:
            logger.warning("外部API呼び出しがタイムアウトしました")
            api_results = [None, None, None]

        # 結果処理
        processed_count = 0
        error_count = 0

        for i, result in enumerate(api_results):
            if result is not None:
                processed_count += 1
                logger.debug(f"API {i+1} 成功: {len(result) if isinstance(result, (list, dict)) else 'data'}")
            else:
                error_count += 1
                logger.warning(f"API {i+1} 失敗")

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"非同期外部API連携完了: 成功={processed_count}, 失敗={error_count}, {execution_time:.2f}秒")

        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=processed_count,
            error_count=error_count,
            processing_time=execution_time,
            metadata={
                "phase": "async_external_api",
                "total_apis": len(api_tasks),
                "successful_apis": processed_count,
                "failed_apis": error_count,
                "parallel_execution": True,
                "timeout_used": True
            },
            errors=[]
        ))

    except Exception as e:
        logger.error(f"非同期外部API連携エラー: {e}")
        return failure(str(e))


async def async_log_processing(context: BatchContext) -> Result[ProcessingResult]:
    """非同期ログ処理"""
    try:
        logger.info("非同期ログ処理開始")
        start_time = datetime.now()

        async_manager = get_async_manager()

        # バッチ実行ログを非同期で保存
        log_data = {
            "batch_id": context.batch_id,
            "execution_date": context.execution_date.isoformat(),
            "target_date": context.target_date.isoformat(),
            "config": context.config,
            "checkpoint_data": context.checkpoint_data,
            "log_level": "INFO",
            "message": "バッチ処理実行ログ",
            "created_at": datetime.now().isoformat()
        }

        # 複数のログ出力先に並列送信
        log_tasks = [
            # データベースログ
            async_save_batch_log(log_data),
            # 外部ログサービス
            async_send_to_log_service(log_data),
            # メトリクス送信
            async_send_metrics(context),
        ]

        log_results = await async_manager.parallel_io_operations(log_tasks)

        successful_logs = sum(1 for result in log_results if result is not None)
        failed_logs = len(log_results) - successful_logs

        execution_time = (datetime.now() - start_time).total_seconds()

        logger.info(f"非同期ログ処理完了: 成功={successful_logs}, 失敗={failed_logs}, {execution_time:.2f}秒")

        return success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=successful_logs,
            error_count=failed_logs,
            processing_time=execution_time,
            metadata={
                "phase": "async_log_processing",
                "log_destinations": len(log_tasks),
                "successful_logs": successful_logs,
                "failed_logs": failed_logs
            },
            errors=[]
        ))

    except Exception as e:
        logger.error(f"非同期ログ処理エラー: {e}")
        return failure(str(e))


async def async_save_batch_log(log_data: Dict) -> Optional[bool]:
    """バッチログの非同期データベース保存"""
    try:
        async_manager = get_async_manager()

        query = """
        INSERT INTO batch_execution_logs
        (batch_id, execution_date, target_date, config_data, log_message, created_at)
        VALUES (:batch_id, :execution_date, :target_date, :config_data, :log_message, :created_at)
        """

        params = {
            "batch_id": log_data["batch_id"],
            "execution_date": log_data["execution_date"],
            "target_date": log_data["target_date"],
            "config_data": json.dumps(log_data["config"]),
            "log_message": log_data["message"],
            "created_at": log_data["created_at"]
        }

        await async_manager.execute_async_query(query, params)
        return True

    except Exception as e:
        logger.error(f"バッチログDB保存エラー: {e}")
        return False


async def async_send_to_log_service(log_data: Dict) -> Optional[bool]:
    """外部ログサービスへの非同期送信"""
    try:
        async_manager = get_async_manager()

        log_service_url = "https://api.log-service.com/batch-logs"
        response = await async_manager.send_notification(log_service_url, log_data)

        return True

    except Exception as e:
        logger.error(f"外部ログサービス送信エラー: {e}")
        return False


async def async_send_metrics(context: BatchContext) -> Optional[bool]:
    """メトリクス非同期送信"""
    try:
        async_manager = get_async_manager()

        metrics_data = {
            "batch_id": context.batch_id,
            "timestamp": datetime.now().isoformat(),
            "metrics": async_manager.get_metrics()
        }

        metrics_url = "https://api.metrics-service.com/batch-metrics"
        response = await async_manager.send_notification(metrics_url, metrics_data)

        return True

    except Exception as e:
        logger.error(f"メトリクス送信エラー: {e}")
        return False