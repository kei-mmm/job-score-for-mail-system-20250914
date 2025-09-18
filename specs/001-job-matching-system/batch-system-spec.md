# 日次バッチ処理システム実装仕様

**作成日**: 2025-09-17
**バージョン**: 1.0.0
**対応フレームワーク**: APScheduler 3.10+
**データモデル準拠**: v2.0.0 (`data-model.md`)
**スコアリング準拠**: `scoring-algorithm-spec.md`

## 1. 概要

バイト求人マッチングシステムの核となる日次バッチ処理システムの詳細実装仕様です。1万人のユーザーに対して40万件のマッチング処理を行い、1万通のメール配信を2時間以内で完了させるシステムを設計します。

### 1.1 処理要件
- **求人データ取込**: 10万件/日（API・CSV連携）
- **マッチング処理**: 40万件生成（1万ユーザー × 40件選定）
- **メール配信**: 1万通（HTML形式、個別最適化）
- **実行時間**: 2時間以内（深夜1:00-3:00）
- **メモリ制約**: 8GB以内（Supabase制限考慮）
- **障害復旧**: チェックポイント方式、自動リトライ

### 1.2 データモデル統合
本仕様は以下のテーブル構造に完全準拠します：
- `jobs`, `jobs_match_raw`, `jobs_contents_raw`
- `users`, `user_profiles`, `user_actions`
- `user_job_mapping`, `daily_job_picks`, `daily_email_queue`
- `semrush_keywords`, `job_enrichment`

## 2. バッチ処理アーキテクチャ

### 2.1 全体フロー

```mermaid
graph TD
    A[深夜1:00 バッチ開始] --> B[求人データ取込]
    B --> C[求人前処理・スコア計算]
    C --> D[ユーザープロファイル更新]
    D --> E[マッチング処理]
    E --> F[求人選定40件/ユーザー]
    F --> G[メール生成]
    G --> H[メール配信]
    H --> I[後処理・ログ出力]
    I --> J[深夜3:00 完了]

    C --> C1[jobs_match_raw更新]
    C --> C2[job_enrichment計算]
    E --> E1[user_job_mapping生成]
    F --> F1[daily_job_picks生成]
    G --> G1[daily_email_queue生成]
```

### 2.2 APScheduler設定

```python
# src/backend/app/batch/scheduler_config.py
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
import logging

class BatchSchedulerConfig:
    """
    APScheduler設定クラス
    """

    def __init__(self, database_url: str):
        self.database_url = database_url
        self.setup_scheduler()

    def setup_scheduler(self):
        """スケジューラーの基本設定"""

        # ジョブストア設定（PostgreSQL）
        jobstores = {
            'default': SQLAlchemyJobStore(url=self.database_url)
        }

        # エグゼキューター設定
        executors = {
            'default': ThreadPoolExecutor(20),  # 並列処理数
            'single': ThreadPoolExecutor(1)     # シーケンシャル処理用
        }

        # ジョブデフォルト設定
        job_defaults = {
            'coalesce': False,      # 複数実行を許可しない
            'max_instances': 1,     # 同時実行インスタンス数
            'misfire_grace_time': 30 # 遅延許容時間（秒）
        }

        self.scheduler = BlockingScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone='Asia/Tokyo'
        )

        # イベントリスナー登録
        self.scheduler.add_listener(
            self.job_listener,
            EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
        )

    def add_daily_batch_job(self):
        """日次バッチジョブの登録"""
        from .daily_batch_main import DailyBatchProcessor

        self.scheduler.add_job(
            func=DailyBatchProcessor.execute_daily_batch,
            trigger='cron',
            hour=1,              # 深夜1時実行
            minute=0,
            second=0,
            id='daily_batch_main',
            name='日次バッチ処理メイン',
            executor='single',    # シーケンシャル実行
            replace_existing=True
        )

        # データクリーンアップジョブ（深夜4時）
        self.scheduler.add_job(
            func=DailyBatchProcessor.cleanup_old_data,
            trigger='cron',
            hour=4,
            minute=0,
            second=0,
            id='daily_cleanup',
            name='日次データクリーンアップ',
            executor='default',
            replace_existing=True
        )

    def job_listener(self, event):
        """ジョブ実行イベントリスナー"""
        if event.exception:
            logging.error(f"ジョブ {event.job_id} でエラーが発生: {event.exception}")
        else:
            logging.info(f"ジョブ {event.job_id} が正常完了")
```

## 3. フェーズ別処理詳細

### 3.1 Phase 1: 求人データ取込処理

```python
# src/backend/app/batch/phases/job_import_processor.py
import asyncio
import pandas as pd
from typing import List, Dict
from sqlalchemy.orm import Session
from ..checkpoint_manager import CheckpointManager
from ..progress_tracker import ProgressTracker

class JobImportProcessor:
    """
    求人データ取込処理クラス
    処理目標: 10万件の求人データを30分以内で取込・更新
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.checkpoint_manager = CheckpointManager(db_session)
        self.progress_tracker = ProgressTracker()

    async def execute_import_phase(self) -> Dict:
        """求人取込フェーズのメイン実行"""

        phase_result = {
            'phase': 'job_import',
            'start_time': datetime.utcnow(),
            'status': 'running'
        }

        try:
            # チェックポイント確認
            checkpoint = await self.checkpoint_manager.get_last_checkpoint('job_import')

            if checkpoint and checkpoint['status'] == 'completed':
                logging.info("求人取込は既に完了済み")
                phase_result['status'] = 'skipped'
                return phase_result

            # 並列取込実行
            import_results = await self.parallel_import_jobs()

            # 取込結果の検証
            validation_result = await self.validate_imported_data()

            # jobs_match_raw と jobs_contents_raw の更新
            await self.update_derived_tables()

            # チェックポイント保存
            await self.checkpoint_manager.save_checkpoint(
                'job_import',
                'completed',
                {
                    'imported_count': import_results['total_imported'],
                    'updated_count': import_results['total_updated'],
                    'validation_passed': validation_result['passed']
                }
            )

            phase_result.update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'metrics': import_results
            })

        except Exception as e:
            logging.error(f"求人取込フェーズでエラー: {e}")
            phase_result.update({
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.utcnow()
            })

        return phase_result

    async def parallel_import_jobs(self) -> Dict:
        """並列求人取込処理"""

        # データソース定義
        import_sources = [
            {
                'name': 'primary_api',
                'type': 'api',
                'endpoint': 'https://api.job-source.com/v1/jobs',
                'expected_count': 70000,
                'batch_size': 1000
            },
            {
                'name': 'secondary_csv',
                'type': 'csv',
                'file_path': '/data/import/daily_jobs.csv',
                'expected_count': 30000,
                'batch_size': 2000
            }
        ]

        # 並列実行タスクの作成
        import_tasks = []
        for source in import_sources:
            if source['type'] == 'api':
                task = self.import_from_api(source)
            elif source['type'] == 'csv':
                task = self.import_from_csv(source)

            import_tasks.append(task)

        # 並列実行
        results = await asyncio.gather(*import_tasks, return_exceptions=True)

        # 結果集計
        total_imported = 0
        total_updated = 0

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logging.error(f"インポートソース {import_sources[i]['name']} でエラー: {result}")
            else:
                total_imported += result['imported']
                total_updated += result['updated']

        return {
            'total_imported': total_imported,
            'total_updated': total_updated,
            'sources_processed': len(import_sources)
        }

    async def import_from_api(self, source_config: Dict) -> Dict:
        """API経由での求人取込"""

        imported_count = 0
        updated_count = 0

        # APIから求人データを取得（ページネーション対応）
        page = 1
        batch_size = source_config['batch_size']

        while True:
            try:
                # API呼び出し
                response = await self.fetch_api_data(
                    source_config['endpoint'],
                    page,
                    batch_size
                )

                if not response['jobs']:
                    break  # データなしで終了

                # バッチ処理でデータベース更新
                batch_result = await self.process_job_batch(response['jobs'])
                imported_count += batch_result['imported']
                updated_count += batch_result['updated']

                # 進捗更新
                self.progress_tracker.update_progress(
                    f"API取込: {imported_count + updated_count}件処理完了"
                )

                page += 1

                # メモリ制約対応: 1万件ごとにガベージコレクション
                if (imported_count + updated_count) % 10000 == 0:
                    import gc
                    gc.collect()

            except Exception as e:
                logging.error(f"API取込でエラー (page {page}): {e}")
                break

        return {
            'imported': imported_count,
            'updated': updated_count,
            'source': source_config['name']
        }

    async def update_derived_tables(self):
        """派生テーブルの更新"""

        # jobs_match_raw テーブルの更新
        await self.update_jobs_match_raw()

        # jobs_contents_raw テーブルの更新
        await self.update_jobs_contents_raw()

    async def update_jobs_match_raw(self):
        """マッチング用軽量テーブルの更新"""

        update_query = """
        INSERT INTO jobs_match_raw (
            job_id, client_cd, endcl_cd, occupation_cd1, occupation_cd2,
            occupation_cd3, salary_type_cd, min_salary, max_salary,
            pref_cd, city_cd, station_cd, employment_type_cd,
            end_at, score, fee, is_delivery, created_at, updated_at
        )
        SELECT
            job_id, client_cd, endcl_cd, occupation_cd1, occupation_cd2,
            occupation_cd3, salary_type_cd, min_salary, max_salary,
            pref_cd, city_cd, station_cd, employment_type_cd,
            end_at, score, fee, is_delivery,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        FROM jobs
        WHERE is_delivery = true
        AND end_at > CURRENT_DATE
        AND mod_date >= CURRENT_DATE - INTERVAL '1 day'
        ON CONFLICT (job_id) DO UPDATE SET
            client_cd = EXCLUDED.client_cd,
            endcl_cd = EXCLUDED.endcl_cd,
            occupation_cd1 = EXCLUDED.occupation_cd1,
            occupation_cd2 = EXCLUDED.occupation_cd2,
            occupation_cd3 = EXCLUDED.occupation_cd3,
            salary_type_cd = EXCLUDED.salary_type_cd,
            min_salary = EXCLUDED.min_salary,
            max_salary = EXCLUDED.max_salary,
            pref_cd = EXCLUDED.pref_cd,
            city_cd = EXCLUDED.city_cd,
            station_cd = EXCLUDED.station_cd,
            employment_type_cd = EXCLUDED.employment_type_cd,
            end_at = EXCLUDED.end_at,
            score = EXCLUDED.score,
            fee = EXCLUDED.fee,
            is_delivery = EXCLUDED.is_delivery,
            updated_at = CURRENT_TIMESTAMP
        """

        await self.db_session.execute(update_query)
        await self.db_session.commit()

        logging.info("jobs_match_raw テーブルの更新完了")
```

### 3.2 Phase 2: スコア計算・求人エンリッチメント

```python
# src/backend/app/batch/phases/scoring_processor.py
from ...services.scoring.score_aggregator import ScoreAggregator
from ...services.scoring.seo_score import SEOScoreCalculator
from ...services.scoring.base_score import BaseScoreCalculator

class ScoringProcessor:
    """
    スコア計算・求人エンリッチメント処理
    処理目標: 10万件の求人に対するスコア計算を45分以内で完了
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.score_aggregator = ScoreAggregator()
        self.seo_calculator = SEOScoreCalculator()
        self.base_calculator = BaseScoreCalculator()

    async def execute_scoring_phase(self) -> Dict:
        """スコア計算フェーズのメイン実行"""

        phase_result = {
            'phase': 'scoring',
            'start_time': datetime.utcnow(),
            'status': 'running'
        }

        try:
            # 前処理: 統計データの準備
            await self.prepare_scoring_data()

            # 並列スコア計算
            scoring_results = await self.parallel_score_calculation()

            # job_enrichment テーブルの更新
            await self.update_job_enrichment(scoring_results)

            phase_result.update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'metrics': {
                    'jobs_scored': scoring_results['total_scored'],
                    'avg_processing_time': scoring_results['avg_time']
                }
            })

        except Exception as e:
            logging.error(f"スコア計算フェーズでエラー: {e}")
            phase_result.update({
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.utcnow()
            })

        return phase_result

    async def parallel_score_calculation(self) -> Dict:
        """並列スコア計算処理"""

        # アクティブな求人データの取得
        active_jobs_query = """
        SELECT job_id, fee, min_salary, max_salary, pref_cd, city_cd,
               endcl_cd, application_name, job_contents, company_name,
               welfare, requirement, occupation_cd1, occupation_cd2,
               employment_type_cd, salary_type_cd
        FROM jobs_match_raw
        WHERE is_delivery = true
        AND end_at > CURRENT_DATE
        AND fee > 500
        """

        jobs_df = pd.read_sql(active_jobs_query, self.db_session.bind)
        logging.info(f"スコア計算対象: {len(jobs_df)}件")

        # チャンクに分割（メモリ制約対応）
        chunk_size = 5000  # 5000件ずつ処理
        chunks = [
            jobs_df[i:i + chunk_size]
            for i in range(0, len(jobs_df), chunk_size)
        ]

        # 並列処理タスクの作成
        scoring_tasks = []
        for i, chunk in enumerate(chunks):
            task = self.process_scoring_chunk(chunk, chunk_id=i)
            scoring_tasks.append(task)

        # 並列実行（最大4並列）
        semaphore = asyncio.Semaphore(4)

        async def limited_task(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[limited_task(task) for task in scoring_tasks],
            return_exceptions=True
        )

        # 結果集計
        total_scored = 0
        total_time = 0

        for result in results:
            if isinstance(result, Exception):
                logging.error(f"スコア計算チャンクでエラー: {result}")
            else:
                total_scored += result['chunk_scored']
                total_time += result['processing_time']

        return {
            'total_scored': total_scored,
            'avg_time': total_time / len(chunks) if chunks else 0
        }

    async def process_scoring_chunk(self, jobs_chunk: pd.DataFrame, chunk_id: int) -> Dict:
        """スコア計算チャンクの処理"""

        start_time = time.time()
        scored_count = 0

        # 統計データの取得
        area_stats = await self.get_area_statistics()
        company_popularity = await self.get_company_popularity()
        keywords_df = await self.get_seo_keywords()

        chunk_results = []

        for _, job in jobs_chunk.iterrows():
            try:
                # 基礎スコア計算
                basic_score = self.base_calculator.calculate_basic_score(
                    job, area_stats, company_popularity
                )

                # SEOスコア計算
                seo_score, matched_keywords = self.seo_calculator.calculate_seo_score(
                    job, keywords_df
                )

                # パーソナライズスコアはユーザー別計算のため0固定
                personalized_score = 0

                # 総合スコア計算
                total_score = self.score_aggregator.aggregate_scores(
                    basic_score, seo_score, personalized_score
                )

                chunk_results.append({
                    'job_id': job['job_id'],
                    'basic_score': basic_score,
                    'seo_score': seo_score,
                    'total_score': total_score,
                    'matched_keywords': matched_keywords,
                    'needs_categories': self.extract_needs_categories(job),
                    'occupation_category': self.classify_occupation(job)
                })

                scored_count += 1

            except Exception as e:
                logging.error(f"求人ID {job['job_id']} のスコア計算エラー: {e}")

        # データベース一括更新
        await self.bulk_update_scores(chunk_results)

        processing_time = time.time() - start_time
        logging.info(f"チャンク {chunk_id}: {scored_count}件完了 ({processing_time:.2f}秒)")

        return {
            'chunk_scored': scored_count,
            'processing_time': processing_time,
            'chunk_id': chunk_id
        }
```

### 3.3 Phase 3: ユーザープロファイル更新

```python
# src/backend/app/batch/phases/profile_processor.py
class UserProfileProcessor:
    """
    ユーザープロファイル更新処理
    処理目標: 1万ユーザーのプロファイル更新を15分以内で完了
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session

    async def execute_profile_update_phase(self) -> Dict:
        """プロファイル更新フェーズのメイン実行"""

        phase_result = {
            'phase': 'profile_update',
            'start_time': datetime.utcnow(),
            'status': 'running'
        }

        try:
            # アクティブユーザーの取得
            active_users = await self.get_active_users()
            logging.info(f"プロファイル更新対象: {len(active_users)}ユーザー")

            # 並列プロファイル更新
            update_results = await self.parallel_profile_update(active_users)

            phase_result.update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'metrics': {
                    'users_updated': update_results['total_updated'],
                    'avg_processing_time': update_results['avg_time']
                }
            })

        except Exception as e:
            logging.error(f"プロファイル更新フェーズでエラー: {e}")
            phase_result.update({
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.utcnow()
            })

        return phase_result

    async def parallel_profile_update(self, users: List[Dict]) -> Dict:
        """並列プロファイル更新処理"""

        # ユーザーをチャンクに分割
        chunk_size = 500  # 500ユーザーずつ処理
        user_chunks = [
            users[i:i + chunk_size]
            for i in range(0, len(users), chunk_size)
        ]

        # 並列処理タスクの作成
        update_tasks = []
        for i, chunk in enumerate(user_chunks):
            task = self.process_profile_chunk(chunk, chunk_id=i)
            update_tasks.append(task)

        # 並列実行（最大8並列）
        semaphore = asyncio.Semaphore(8)

        async def limited_task(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[limited_task(task) for task in update_tasks],
            return_exceptions=True
        )

        # 結果集計
        total_updated = 0
        total_time = 0

        for result in results:
            if isinstance(result, Exception):
                logging.error(f"プロファイル更新チャンクでエラー: {result}")
            else:
                total_updated += result['chunk_updated']
                total_time += result['processing_time']

        return {
            'total_updated': total_updated,
            'avg_time': total_time / len(user_chunks) if user_chunks else 0
        }

    async def process_profile_chunk(self, users_chunk: List[Dict], chunk_id: int) -> Dict:
        """プロファイル更新チャンクの処理"""

        start_time = time.time()
        updated_count = 0

        for user in users_chunk:
            try:
                # 過去6ヶ月の応募履歴を取得
                user_actions = await self.get_user_actions(
                    user['user_id'],
                    days=180
                )

                if user_actions:
                    # プロファイルデータの計算
                    profile_data = await self.calculate_profile_data(user_actions)

                    # データベース更新
                    await self.update_user_profile(user['user_id'], profile_data)
                    updated_count += 1

            except Exception as e:
                logging.error(f"ユーザー {user['user_id']} のプロファイル更新エラー: {e}")

        processing_time = time.time() - start_time
        logging.info(f"プロファイルチャンク {chunk_id}: {updated_count}件完了 ({processing_time:.2f}秒)")

        return {
            'chunk_updated': updated_count,
            'processing_time': processing_time,
            'chunk_id': chunk_id
        }

    async def calculate_profile_data(self, user_actions: List[Dict]) -> Dict:
        """プロファイルデータの計算"""

        from collections import Counter

        # カテゴリ別集計
        pref_counter = Counter()
        city_counter = Counter()
        occupation_counter = Counter()
        employment_counter = Counter()
        salary_type_counter = Counter()
        endcl_counter = Counter()

        salary_values = []

        for action in user_actions:
            if action['action_type'] == 'applied':
                # 応募データのみを対象
                pref_counter[action['pref_cd']] += 1
                city_counter[action['city_cd']] += 1
                occupation_counter[action['occupation_cd1']] += 1
                employment_counter[action['employment_type_cd']] += 1
                salary_type_counter[action['salary_type_cd']] += 1
                endcl_counter[action['endcl_cd']] += 1

                # 給与統計
                if action['min_salary'] and action['max_salary']:
                    avg_salary = (action['min_salary'] + action['max_salary']) / 2
                    salary_values.append(avg_salary)
                elif action['min_salary']:
                    salary_values.append(action['min_salary'])

        # 統計計算
        salary_stats = {}
        if salary_values:
            salary_stats = {
                'avg': sum(salary_values) / len(salary_values),
                'std': statistics.stdev(salary_values) if len(salary_values) > 1 else 0,
                'min': min(salary_values),
                'max': max(salary_values)
            }

        # フォーマット文字列の生成
        profile_data = {
            'applied_pref_cds': self.format_frequency_string(pref_counter),
            'applied_city_cds': self.format_frequency_string(city_counter),
            'applied_occupation_cd1s': self.format_frequency_string(occupation_counter),
            'applied_employment_type_cds': self.format_frequency_string(employment_counter),
            'applied_salary_type_cds': self.format_frequency_string(salary_type_counter),
            'applied_endcl_cds': self.format_frequency_string(endcl_counter),
            'applied_salary_stats': salary_stats,
            'total_applications': len([a for a in user_actions if a['action_type'] == 'applied']),
            'profile_updated_at': datetime.utcnow()
        }

        return profile_data

    def format_frequency_string(self, counter: Counter) -> str:
        """頻度カウンターを文字列形式に変換"""
        # 例: "1:5,2:3,3:1" -> ID1が5回、ID2が3回、ID3が1回
        return ','.join([f"{k}:{v}" for k, v in counter.most_common()])
```

### 3.4 Phase 4: マッチング処理・求人選定

```python
# src/backend/app/batch/phases/matching_processor.py
from ...services.job_selection.selection_engine import JobSelectionEngine
from ...services.scoring.personalized_score import PersonalizedScoreCalculator

class MatchingProcessor:
    """
    マッチング処理・40件求人選定
    処理目標: 1万ユーザー × 40件 = 40万件の選定を45分以内で完了
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.selection_engine = JobSelectionEngine()
        self.personalized_calculator = PersonalizedScoreCalculator()

    async def execute_matching_phase(self) -> Dict:
        """マッチング処理フェーズのメイン実行"""

        phase_result = {
            'phase': 'job_matching',
            'start_time': datetime.utcnow(),
            'status': 'running'
        }

        try:
            # 今日の処理日を設定
            processing_date = datetime.utcnow().date()

            # アクティブユーザーの取得
            active_users = await self.get_active_users_for_matching()

            # 求人データの前処理
            jobs_data = await self.prepare_jobs_for_matching()

            # 並列マッチング処理
            matching_results = await self.parallel_matching_process(
                active_users, jobs_data, processing_date
            )

            # daily_job_picks テーブルの更新
            await self.save_job_picks(matching_results, processing_date)

            phase_result.update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'metrics': {
                    'users_processed': matching_results['total_users'],
                    'jobs_selected': matching_results['total_selections'],
                    'avg_processing_time': matching_results['avg_time']
                }
            })

        except Exception as e:
            logging.error(f"マッチング処理フェーズでエラー: {e}")
            phase_result.update({
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.utcnow()
            })

        return phase_result

    async def parallel_matching_process(
        self,
        users: List[Dict],
        jobs_data: Dict,
        processing_date: datetime.date
    ) -> Dict:
        """並列マッチング処理"""

        # ユーザーをチャンクに分割（100ユーザーずつ）
        chunk_size = 100
        user_chunks = [
            users[i:i + chunk_size]
            for i in range(0, len(users), chunk_size)
        ]

        # 並列処理タスクの作成
        matching_tasks = []
        for i, chunk in enumerate(user_chunks):
            task = self.process_matching_chunk(
                chunk, jobs_data, processing_date, chunk_id=i
            )
            matching_tasks.append(task)

        # 並列実行（最大10並列）
        semaphore = asyncio.Semaphore(10)

        async def limited_task(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[limited_task(task) for task in matching_tasks],
            return_exceptions=True
        )

        # 結果集計
        total_users = 0
        total_selections = 0
        total_time = 0

        for result in results:
            if isinstance(result, Exception):
                logging.error(f"マッチング処理チャンクでエラー: {result}")
            else:
                total_users += result['chunk_users']
                total_selections += result['chunk_selections']
                total_time += result['processing_time']

        return {
            'total_users': total_users,
            'total_selections': total_selections,
            'avg_time': total_time / len(user_chunks) if user_chunks else 0
        }

    async def process_matching_chunk(
        self,
        users_chunk: List[Dict],
        jobs_data: Dict,
        processing_date: datetime.date,
        chunk_id: int
    ) -> Dict:
        """マッチング処理チャンクの処理"""

        start_time = time.time()
        chunk_users = 0
        chunk_selections = 0

        # チャンク内のすべてのマッピングデータ
        chunk_mappings = []

        for user in users_chunk:
            try:
                # ユーザープロファイルの取得
                user_profile = await self.get_user_profile(user['user_id'])

                # パーソナライズスコア計算（全求人対象）
                personalized_scores = await self.calculate_personalized_scores_batch(
                    user, user_profile, jobs_data['active_jobs']
                )

                # 40件求人選定
                selected_jobs = self.selection_engine.select_40_jobs(
                    user, user_profile, jobs_data, personalized_scores
                )

                # user_job_mapping データの準備
                for rank, job_selection in enumerate(selected_jobs, 1):
                    mapping_data = {
                        'mapping_id': str(uuid.uuid4()),
                        'user_id': user['user_id'],
                        'job_id': job_selection['job_id'],
                        'mapping_date': processing_date,
                        'personalized_score': job_selection['personalized_score'],
                        'rank_in_user': rank,
                        'is_selected': True,
                        'selection_reason': job_selection['section'],
                        'match_details': job_selection['match_details']
                    }
                    chunk_mappings.append(mapping_data)

                chunk_users += 1
                chunk_selections += len(selected_jobs)

            except Exception as e:
                logging.error(f"ユーザー {user['user_id']} のマッチング処理エラー: {e}")

        # データベース一括挿入
        if chunk_mappings:
            await self.bulk_insert_mappings(chunk_mappings)

        processing_time = time.time() - start_time
        logging.info(f"マッチングチャンク {chunk_id}: {chunk_users}ユーザー、{chunk_selections}件選定完了 ({processing_time:.2f}秒)")

        return {
            'chunk_users': chunk_users,
            'chunk_selections': chunk_selections,
            'processing_time': processing_time,
            'chunk_id': chunk_id
        }

    async def calculate_personalized_scores_batch(
        self,
        user: Dict,
        user_profile: Dict,
        jobs: List[Dict]
    ) -> Dict[int, float]:
        """ユーザー単位のパーソナライズスコア一括計算"""

        personalized_scores = {}

        for job in jobs:
            try:
                score = self.personalized_calculator.calculate_personalized_score(
                    job, user_profile
                )
                personalized_scores[job['job_id']] = score

            except Exception as e:
                logging.error(f"求人ID {job['job_id']} のパーソナライズスコア計算エラー: {e}")
                personalized_scores[job['job_id']] = 50  # デフォルトスコア

        return personalized_scores
```

### 3.5 Phase 5: メール生成・配信

```python
# src/backend/app/batch/phases/email_processor.py
from ...services.ai.email_subject_generator import EmailSubjectGenerator
from ...services.email.email_template_engine import EmailTemplateEngine
from ...services.email.smtp_client import SMTPClient

class EmailProcessor:
    """
    メール生成・配信処理
    処理目標: 1万通のメール生成・配信を30分以内で完了
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.subject_generator = EmailSubjectGenerator()
        self.template_engine = EmailTemplateEngine()
        self.smtp_client = SMTPClient()

    async def execute_email_phase(self) -> Dict:
        """メール処理フェーズのメイン実行"""

        phase_result = {
            'phase': 'email_processing',
            'start_time': datetime.utcnow(),
            'status': 'running'
        }

        try:
            # 配信対象ユーザーの取得
            delivery_targets = await self.get_delivery_targets()

            # メール生成処理
            generation_results = await self.parallel_email_generation(delivery_targets)

            # メール配信処理
            delivery_results = await self.parallel_email_delivery()

            phase_result.update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'metrics': {
                    'emails_generated': generation_results['total_generated'],
                    'emails_sent': delivery_results['total_sent'],
                    'delivery_rate': delivery_results['success_rate']
                }
            })

        except Exception as e:
            logging.error(f"メール処理フェーズでエラー: {e}")
            phase_result.update({
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.utcnow()
            })

        return phase_result

    async def parallel_email_generation(self, targets: List[Dict]) -> Dict:
        """並列メール生成処理"""

        # 対象をチャンクに分割（200ユーザーずつ）
        chunk_size = 200
        target_chunks = [
            targets[i:i + chunk_size]
            for i in range(0, len(targets), chunk_size)
        ]

        # 並列処理タスクの作成
        generation_tasks = []
        for i, chunk in enumerate(target_chunks):
            task = self.process_email_generation_chunk(chunk, chunk_id=i)
            generation_tasks.append(task)

        # 並列実行（最大8並列）
        semaphore = asyncio.Semaphore(8)

        async def limited_task(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[limited_task(task) for task in generation_tasks],
            return_exceptions=True
        )

        # 結果集計
        total_generated = 0

        for result in results:
            if isinstance(result, Exception):
                logging.error(f"メール生成チャンクでエラー: {result}")
            else:
                total_generated += result['chunk_generated']

        return {
            'total_generated': total_generated
        }

    async def process_email_generation_chunk(
        self,
        targets_chunk: List[Dict],
        chunk_id: int
    ) -> Dict:
        """メール生成チャンクの処理"""

        start_time = time.time()
        chunk_generated = 0

        # チャンク内のすべてのメールキューデータ
        chunk_email_queue = []

        for target in targets_chunk:
            try:
                # ユーザーの40件求人データを取得
                user_job_picks = await self.get_user_job_picks(
                    target['user_id'],
                    datetime.utcnow().date()
                )

                if not user_job_picks:
                    continue

                # セクション別に求人を整理
                job_sections = self.organize_jobs_by_section(user_job_picks)

                # AI件名生成
                email_subject = await self.subject_generator.generate_email_subject(
                    target, job_sections
                )

                # メール本文生成
                email_content = await self.template_engine.generate_email_content(
                    target, job_sections, email_subject
                )

                # メールキューデータの準備
                queue_data = {
                    'queue_id': str(uuid.uuid4()),
                    'user_id': target['user_id'],
                    'delivery_date': datetime.utcnow().date(),
                    'user_name': target.get('name', ''),
                    'user_location': target.get('location', ''),
                    'email_subject': email_subject,
                    'email_catchphrase': email_content['catchphrase'],
                    'email_intro': email_content['intro'],
                    'top5_jobs': job_sections.get('personalized_top5', []),
                    'area_top10_jobs': job_sections.get('area_top10', []),
                    'local_top10_jobs': job_sections.get('local_top10', []),
                    'special_jobs': job_sections.get('special_benefits', []),
                    'total_job_count': len(user_job_picks),
                    'mypage_url': f"https://job-system.com/mypage/{target['user_id']}",
                    'unsubscribe_url': f"https://job-system.com/unsubscribe/{target['user_id']}",
                    'delivery_status': 'pending',
                    'scheduled_at': datetime.utcnow() + timedelta(minutes=30),  # 30分後配信
                    'delivery_metadata': {
                        'generation_time': datetime.utcnow().isoformat(),
                        'template_version': '2.0',
                        'ai_model_used': 'gpt-4o-mini'
                    }
                }

                chunk_email_queue.append(queue_data)
                chunk_generated += 1

            except Exception as e:
                logging.error(f"ユーザー {target['user_id']} のメール生成エラー: {e}")

        # データベース一括挿入
        if chunk_email_queue:
            await self.bulk_insert_email_queue(chunk_email_queue)

        processing_time = time.time() - start_time
        logging.info(f"メール生成チャンク {chunk_id}: {chunk_generated}件完了 ({processing_time:.2f}秒)")

        return {
            'chunk_generated': chunk_generated,
            'processing_time': processing_time,
            'chunk_id': chunk_id
        }

    async def parallel_email_delivery(self) -> Dict:
        """並列メール配信処理"""

        # 配信待ちメールの取得
        pending_emails_query = """
        SELECT queue_id, user_id, email_subject, user_name,
               top5_jobs, area_top10_jobs, local_top10_jobs, special_jobs,
               mypage_url, unsubscribe_url
        FROM daily_email_queue
        WHERE delivery_status = 'pending'
        AND scheduled_at <= CURRENT_TIMESTAMP
        ORDER BY scheduled_at
        """

        pending_emails = await self.db_session.execute(pending_emails_query).fetchall()

        # 配信チャンクに分割（100通ずつ）
        chunk_size = 100
        email_chunks = [
            pending_emails[i:i + chunk_size]
            for i in range(0, len(pending_emails), chunk_size)
        ]

        # 並列配信実行
        delivery_tasks = []
        for i, chunk in enumerate(email_chunks):
            task = self.process_email_delivery_chunk(chunk, chunk_id=i)
            delivery_tasks.append(task)

        # 並列実行（最大5並列、SMTP制限考慮）
        semaphore = asyncio.Semaphore(5)

        async def limited_task(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[limited_task(task) for task in delivery_tasks],
            return_exceptions=True
        )

        # 結果集計
        total_sent = 0
        total_failed = 0

        for result in results:
            if isinstance(result, Exception):
                logging.error(f"メール配信チャンクでエラー: {result}")
            else:
                total_sent += result['chunk_sent']
                total_failed += result['chunk_failed']

        success_rate = total_sent / (total_sent + total_failed) if (total_sent + total_failed) > 0 else 0

        return {
            'total_sent': total_sent,
            'total_failed': total_failed,
            'success_rate': success_rate
        }
```

## 4. 障害復旧・モニタリング

### 4.1 チェックポイント管理

```python
# src/backend/app/batch/checkpoint_manager.py
class CheckpointManager:
    """
    バッチ処理のチェックポイント管理
    各フェーズの状態を記録し、障害時の復旧を支援
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.checkpoint_table = 'batch_processing_checkpoints'

    async def save_checkpoint(
        self,
        phase: str,
        status: str,
        metadata: Dict = None
    ):
        """チェックポイントの保存"""

        checkpoint_data = {
            'checkpoint_id': str(uuid.uuid4()),
            'batch_date': datetime.utcnow().date(),
            'phase': phase,
            'status': status,
            'metadata': metadata or {},
            'created_at': datetime.utcnow()
        }

        insert_query = f"""
        INSERT INTO {self.checkpoint_table}
        (checkpoint_id, batch_date, phase, status, metadata, created_at)
        VALUES (%(checkpoint_id)s, %(batch_date)s, %(phase)s,
                %(status)s, %(metadata)s, %(created_at)s)
        ON CONFLICT (batch_date, phase) DO UPDATE SET
            status = EXCLUDED.status,
            metadata = EXCLUDED.metadata,
            created_at = EXCLUDED.created_at
        """

        await self.db_session.execute(insert_query, checkpoint_data)
        await self.db_session.commit()

        logging.info(f"チェックポイント保存: {phase} - {status}")

    async def get_last_checkpoint(self, phase: str) -> Dict:
        """最新チェックポイントの取得"""

        query = f"""
        SELECT checkpoint_id, batch_date, phase, status, metadata, created_at
        FROM {self.checkpoint_table}
        WHERE batch_date = CURRENT_DATE
        AND phase = %(phase)s
        ORDER BY created_at DESC
        LIMIT 1
        """

        result = await self.db_session.execute(query, {'phase': phase}).fetchone()

        if result:
            return {
                'checkpoint_id': result['checkpoint_id'],
                'batch_date': result['batch_date'],
                'phase': result['phase'],
                'status': result['status'],
                'metadata': result['metadata'],
                'created_at': result['created_at']
            }

        return None

    async def get_batch_status(self) -> Dict:
        """バッチ全体の実行状況を取得"""

        query = f"""
        SELECT phase, status, metadata, created_at
        FROM {self.checkpoint_table}
        WHERE batch_date = CURRENT_DATE
        ORDER BY created_at
        """

        results = await self.db_session.execute(query).fetchall()

        status_summary = {
            'batch_date': datetime.utcnow().date(),
            'phases': {},
            'overall_status': 'not_started'
        }

        for result in results:
            status_summary['phases'][result['phase']] = {
                'status': result['status'],
                'metadata': result['metadata'],
                'timestamp': result['created_at']
            }

        # 全体ステータスの判定
        if not status_summary['phases']:
            status_summary['overall_status'] = 'not_started'
        elif any(p['status'] == 'failed' for p in status_summary['phases'].values()):
            status_summary['overall_status'] = 'failed'
        elif any(p['status'] == 'running' for p in status_summary['phases'].values()):
            status_summary['overall_status'] = 'running'
        elif all(p['status'] == 'completed' for p in status_summary['phases'].values()):
            status_summary['overall_status'] = 'completed'
        else:
            status_summary['overall_status'] = 'partial'

        return status_summary
```

### 4.2 障害復旧戦略

```python
# src/backend/app/batch/recovery_manager.py
class BatchRecoveryManager:
    """
    バッチ処理の障害復旧管理
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        self.checkpoint_manager = CheckpointManager(db_session)

    async def execute_recovery_batch(self) -> Dict:
        """障害復旧バッチの実行"""

        # 昨日のバッチ状況を確認
        yesterday = datetime.utcnow().date() - timedelta(days=1)
        recovery_status = await self.assess_recovery_needs(yesterday)

        if not recovery_status['needs_recovery']:
            logging.info("復旧が必要なバッチ処理はありません")
            return {'status': 'no_recovery_needed'}

        logging.info(f"復旧対象フェーズ: {recovery_status['failed_phases']}")

        # 失敗したフェーズから再実行
        recovery_results = {}

        for failed_phase in recovery_status['failed_phases']:
            try:
                result = await self.recover_phase(failed_phase, yesterday)
                recovery_results[failed_phase] = result

            except Exception as e:
                logging.error(f"フェーズ {failed_phase} の復旧に失敗: {e}")
                recovery_results[failed_phase] = {
                    'status': 'recovery_failed',
                    'error': str(e)
                }

        return {
            'status': 'recovery_completed',
            'recovery_date': yesterday,
            'results': recovery_results
        }

    async def recover_phase(self, phase: str, target_date: datetime.date) -> Dict:
        """個別フェーズの復旧処理"""

        phase_processors = {
            'job_import': 'JobImportProcessor',
            'scoring': 'ScoringProcessor',
            'profile_update': 'UserProfileProcessor',
            'job_matching': 'MatchingProcessor',
            'email_processing': 'EmailProcessor'
        }

        if phase not in phase_processors:
            raise ValueError(f"未知のフェーズ: {phase}")

        # 該当フェーズの実行
        processor_class = phase_processors[phase]

        if phase == 'job_import':
            from .phases.job_import_processor import JobImportProcessor
            processor = JobImportProcessor(self.db_session)
            result = await processor.execute_import_phase()

        elif phase == 'scoring':
            from .phases.scoring_processor import ScoringProcessor
            processor = ScoringProcessor(self.db_session)
            result = await processor.execute_scoring_phase()

        elif phase == 'profile_update':
            from .phases.profile_processor import UserProfileProcessor
            processor = UserProfileProcessor(self.db_session)
            result = await processor.execute_profile_update_phase()

        elif phase == 'job_matching':
            from .phases.matching_processor import MatchingProcessor
            processor = MatchingProcessor(self.db_session)
            result = await processor.execute_matching_phase()

        elif phase == 'email_processing':
            from .phases.email_processor import EmailProcessor
            processor = EmailProcessor(self.db_session)
            result = await processor.execute_email_phase()

        return result
```

### 4.3 パフォーマンスモニタリング

```python
# src/backend/app/batch/monitoring/performance_monitor.py
class BatchPerformanceMonitor:
    """
    バッチ処理のパフォーマンス監視
    """

    def __init__(self):
        self.metrics = {}

    async def start_monitoring(self, batch_id: str):
        """監視開始"""

        self.metrics[batch_id] = {
            'start_time': time.time(),
            'memory_usage': [],
            'cpu_usage': [],
            'database_queries': 0,
            'processed_records': 0
        }

        # 定期監視タスクの開始
        asyncio.create_task(self.periodic_monitoring(batch_id))

    async def periodic_monitoring(self, batch_id: str):
        """定期監視（30秒間隔）"""

        while batch_id in self.metrics:
            try:
                # メモリ使用量の監視
                import psutil
                memory_usage = psutil.virtual_memory().percent
                cpu_usage = psutil.cpu_percent(interval=1)

                self.metrics[batch_id]['memory_usage'].append(memory_usage)
                self.metrics[batch_id]['cpu_usage'].append(cpu_usage)

                # アラート判定
                if memory_usage > 90:
                    logging.warning(f"メモリ使用量が危険レベル: {memory_usage}%")
                    await self.send_alert(
                        f"バッチ {batch_id}: メモリ使用量 {memory_usage}%"
                    )

                if cpu_usage > 95:
                    logging.warning(f"CPU使用量が危険レベル: {cpu_usage}%")

                await asyncio.sleep(30)  # 30秒間隔

            except Exception as e:
                logging.error(f"監視処理でエラー: {e}")
                break

    async def record_database_query(self, batch_id: str):
        """データベースクエリの記録"""
        if batch_id in self.metrics:
            self.metrics[batch_id]['database_queries'] += 1

    async def record_processed_records(self, batch_id: str, count: int):
        """処理済みレコード数の記録"""
        if batch_id in self.metrics:
            self.metrics[batch_id]['processed_records'] += count

    async def finish_monitoring(self, batch_id: str) -> Dict:
        """監視終了と結果取得"""

        if batch_id not in self.metrics:
            return {}

        metrics = self.metrics[batch_id]
        end_time = time.time()
        total_time = end_time - metrics['start_time']

        performance_summary = {
            'batch_id': batch_id,
            'total_execution_time': total_time,
            'avg_memory_usage': sum(metrics['memory_usage']) / len(metrics['memory_usage']) if metrics['memory_usage'] else 0,
            'max_memory_usage': max(metrics['memory_usage']) if metrics['memory_usage'] else 0,
            'avg_cpu_usage': sum(metrics['cpu_usage']) / len(metrics['cpu_usage']) if metrics['cpu_usage'] else 0,
            'max_cpu_usage': max(metrics['cpu_usage']) if metrics['cpu_usage'] else 0,
            'total_database_queries': metrics['database_queries'],
            'total_processed_records': metrics['processed_records'],
            'processing_rate': metrics['processed_records'] / total_time if total_time > 0 else 0
        }

        # メトリクスをクリア
        del self.metrics[batch_id]

        return performance_summary
```

## 5. 実装優先順位とファイル構成

### 5.1 実装優先順位

1. **Phase 1: 基盤インフラ**（優先度: 最高）
   - `src/backend/app/batch/scheduler_config.py`
   - `src/backend/app/batch/checkpoint_manager.py`
   - `src/backend/app/batch/progress_tracker.py`

2. **Phase 2: コア処理**（優先度: 高）
   - `src/backend/app/batch/phases/job_import_processor.py`
   - `src/backend/app/batch/phases/scoring_processor.py`
   - `src/backend/app/batch/phases/matching_processor.py`

3. **Phase 3: メール処理**（優先度: 高）
   - `src/backend/app/batch/phases/profile_processor.py`
   - `src/backend/app/batch/phases/email_processor.py`

4. **Phase 4: 監視・復旧**（優先度: 中）
   - `src/backend/app/batch/recovery_manager.py`
   - `src/backend/app/batch/monitoring/performance_monitor.py`

5. **Phase 5: 最適化・テスト**（優先度: 中）
   - `tests/test_batch_processing.py`
   - `src/backend/app/batch/optimization/memory_optimizer.py`

### 5.2 推奨ディレクトリ構成

```
src/backend/app/batch/
├── __init__.py
├── daily_batch_main.py          # メインバッチ実行エントリーポイント
├── scheduler_config.py          # APScheduler設定
├── checkpoint_manager.py        # チェックポイント管理
├── recovery_manager.py          # 障害復旧管理
├── progress_tracker.py          # 進捗追跡
├── phases/
│   ├── __init__.py
│   ├── job_import_processor.py      # 求人データ取込
│   ├── scoring_processor.py         # スコア計算・エンリッチメント
│   ├── profile_processor.py         # ユーザープロファイル更新
│   ├── matching_processor.py        # マッチング・求人選定
│   └── email_processor.py           # メール生成・配信
├── monitoring/
│   ├── __init__.py
│   ├── performance_monitor.py       # パフォーマンス監視
│   ├── alert_manager.py             # アラート管理
│   └── metrics_collector.py        # メトリクス収集
├── optimization/
│   ├── __init__.py
│   ├── memory_optimizer.py          # メモリ最適化
│   └── parallel_executor.py         # 並列実行最適化
└── utils/
    ├── __init__.py
    ├── database_utils.py            # データベースユーティリティ
    ├── batch_logger.py              # バッチ専用ログ
    └── notification_utils.py        # 通知ユーティリティ
```

## 6. パフォーマンス最適化戦略

### 6.1 メモリ制約対応

```python
# src/backend/app/batch/optimization/memory_optimizer.py
class MemoryOptimizer:
    """
    メモリ使用量最適化
    8GB制限内での効率的な処理を実現
    """

    @staticmethod
    def calculate_optimal_chunk_size(
        total_records: int,
        record_size_bytes: int,
        available_memory_gb: float = 6.0  # 8GBの75%を使用
    ) -> int:
        """最適なチャンクサイズの計算"""

        available_bytes = available_memory_gb * 1024 * 1024 * 1024

        # 安全マージンを考慮（50%）
        safe_memory = available_bytes * 0.5

        optimal_chunk_size = int(safe_memory / record_size_bytes)

        # 最小・最大制限
        min_chunk_size = 100
        max_chunk_size = 10000

        return max(min_chunk_size, min(optimal_chunk_size, max_chunk_size))

    @staticmethod
    async def monitor_memory_usage():
        """メモリ使用量の監視"""
        import psutil

        memory = psutil.virtual_memory()

        if memory.percent > 85:
            # 緊急ガベージコレクション
            import gc
            gc.collect()

            logging.warning(f"メモリ使用量: {memory.percent}% - ガベージコレクション実行")

            # 再チェック
            memory = psutil.virtual_memory()
            if memory.percent > 90:
                raise MemoryError(f"メモリ不足: {memory.percent}%")

        return memory.percent
```

### 6.2 データベース最適化

```python
# src/backend/app/batch/optimization/database_optimizer.py
class DatabaseOptimizer:
    """
    データベースクエリ最適化
    """

    @staticmethod
    def get_optimized_connection_pool():
        """最適化されたコネクションプール設定"""

        from sqlalchemy import create_engine
        from sqlalchemy.pool import QueuePool

        # バッチ処理用の最適化設定
        engine = create_engine(
            DATABASE_URL,
            poolclass=QueuePool,
            pool_size=20,              # 並列処理数に合わせて調整
            max_overflow=30,           # 追加接続数
            pool_pre_ping=True,        # 接続確認
            pool_recycle=3600,         # 1時間で接続リサイクル
            echo=False                 # SQLログを無効化（パフォーマンス向上）
        )

        return engine

    @staticmethod
    async def execute_bulk_insert(
        session: Session,
        table_name: str,
        data: List[Dict],
        batch_size: int = 1000
    ):
        """高速一括挿入"""

        from sqlalchemy import text

        # データをバッチに分割
        for i in range(0, len(data), batch_size):
            batch = data[i:i + batch_size]

            # VALUES句を動的生成
            columns = list(batch[0].keys())
            values_placeholder = ','.join([
                f"({','.join([f':param_{j}_{col}' for col in columns])})"
                for j in range(len(batch))
            ])

            # パラメータ辞書を作成
            params = {}
            for j, row in enumerate(batch):
                for col in columns:
                    params[f'param_{j}_{col}'] = row[col]

            # 一括挿入実行
            query = f"""
            INSERT INTO {table_name} ({','.join(columns)})
            VALUES {values_placeholder}
            """

            await session.execute(text(query), params)

        await session.commit()
```

## 7. テスト戦略

### 7.1 ユニットテスト

```python
# tests/test_batch_processing.py
import pytest
import asyncio
from unittest.mock import Mock, patch
from src.backend.app.batch.phases.matching_processor import MatchingProcessor

class TestBatchProcessing:
    """バッチ処理のテストスイート"""

    @pytest.mark.asyncio
    async def test_matching_processor_performance(self):
        """マッチング処理のパフォーマンステスト"""

        # モックデータの準備
        mock_users = [{'user_id': f'user_{i}'} for i in range(1000)]
        mock_jobs = [{'job_id': i} for i in range(10000)]

        processor = MatchingProcessor(Mock())

        start_time = time.time()

        # 1000ユーザー × 10000求人のマッチング処理をテスト
        with patch.object(processor, 'get_active_users_for_matching', return_value=mock_users):
            with patch.object(processor, 'prepare_jobs_for_matching', return_value={'active_jobs': mock_jobs}):
                result = await processor.execute_matching_phase()

        execution_time = time.time() - start_time

        # パフォーマンス要件の検証
        assert execution_time < 45 * 60  # 45分以内
        assert result['status'] == 'completed'
        assert result['metrics']['users_processed'] == 1000

    @pytest.mark.asyncio
    async def test_memory_usage_optimization(self):
        """メモリ使用量最適化のテスト"""

        from src.backend.app.batch.optimization.memory_optimizer import MemoryOptimizer

        # 最適チャンクサイズの計算テスト
        chunk_size = MemoryOptimizer.calculate_optimal_chunk_size(
            total_records=100000,
            record_size_bytes=1024,  # 1KB per record
            available_memory_gb=6.0
        )

        assert 100 <= chunk_size <= 10000

        # メモリ監視テスト
        memory_percent = await MemoryOptimizer.monitor_memory_usage()
        assert isinstance(memory_percent, float)
        assert 0 <= memory_percent <= 100
```

### 7.2 統合テスト

```python
# tests/test_batch_integration.py
class TestBatchIntegration:
    """バッチ処理の統合テスト"""

    @pytest.mark.asyncio
    async def test_full_batch_execution(self):
        """フルバッチ実行の統合テスト"""

        # テスト用の小規模データでフルバッチを実行
        test_config = {
            'user_count': 100,
            'job_count': 1000,
            'expected_execution_time': 600  # 10分以内
        }

        # バッチ実行
        from src.backend.app.batch.daily_batch_main import DailyBatchProcessor

        processor = DailyBatchProcessor()
        result = await processor.execute_daily_batch(test_mode=True)

        # 結果検証
        assert result['overall_status'] == 'completed'
        assert all(
            phase['status'] == 'completed'
            for phase in result['phases'].values()
        )

        # データ整合性検証
        await self.verify_data_consistency()

    async def verify_data_consistency(self):
        """データ整合性の検証"""

        # user_job_mapping と daily_job_picks の整合性
        mapping_count_query = """
        SELECT COUNT(*) as mapping_count
        FROM user_job_mapping
        WHERE mapping_date = CURRENT_DATE
        """

        picks_count_query = """
        SELECT COUNT(*) as picks_count
        FROM daily_job_picks
        WHERE pick_date = CURRENT_DATE
        """

        # 1ユーザーあたり40件の選定が正しく行われているかチェック
        user_selection_query = """
        SELECT user_id, COUNT(*) as selection_count
        FROM user_job_mapping
        WHERE mapping_date = CURRENT_DATE
        GROUP BY user_id
        HAVING COUNT(*) != 40
        """

        # 検証実行（実装時に詳細化）
        pass
```

## 8. 運用・保守

### 8.1 ログ設定

```python
# src/backend/app/batch/utils/batch_logger.py
import logging
import sys
from datetime import datetime

class BatchLogger:
    """バッチ処理専用ログ設定"""

    @staticmethod
    def setup_logging():
        """ログ設定の初期化"""

        # ログフォーマット
        log_format = (
            '%(asctime)s - %(name)s - %(levelname)s - '
            '[%(filename)s:%(lineno)d] - %(message)s'
        )

        # ファイルハンドラー（日別）
        today = datetime.utcnow().strftime('%Y%m%d')
        file_handler = logging.FileHandler(
            f'/var/log/batch/daily_batch_{today}.log'
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter(log_format))

        # コンソールハンドラー
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter(log_format))

        # ルートロガー設定
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)

        # バッチ専用ロガー
        batch_logger = logging.getLogger('batch_processing')
        batch_logger.setLevel(logging.DEBUG)

        return batch_logger
```

### 8.2 アラート設定

```python
# src/backend/app/batch/monitoring/alert_manager.py
class AlertManager:
    """アラート管理"""

    def __init__(self, notification_config: Dict):
        self.notification_config = notification_config

    async def send_alert(self, alert_type: str, message: str, severity: str = 'warning'):
        """アラート送信"""

        alert_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'alert_type': alert_type,
            'message': message,
            'severity': severity,
            'system': 'job_matching_batch'
        }

        # Slack通知
        if self.notification_config.get('slack_enabled'):
            await self.send_slack_alert(alert_data)

        # メール通知（重要度高の場合のみ）
        if severity in ['critical', 'error'] and self.notification_config.get('email_enabled'):
            await self.send_email_alert(alert_data)

        # ログ出力
        log_level = {
            'info': logging.info,
            'warning': logging.warning,
            'error': logging.error,
            'critical': logging.critical
        }.get(severity, logging.warning)

        log_level(f"アラート: {alert_type} - {message}")

    async def send_slack_alert(self, alert_data: Dict):
        """Slack通知"""

        import aiohttp

        webhook_url = self.notification_config['slack_webhook_url']

        slack_payload = {
            'text': f"バッチ処理アラート: {alert_data['alert_type']}",
            'attachments': [{
                'color': {
                    'info': 'good',
                    'warning': 'warning',
                    'error': 'danger',
                    'critical': 'danger'
                }.get(alert_data['severity'], 'warning'),
                'fields': [
                    {'title': 'メッセージ', 'value': alert_data['message'], 'short': False},
                    {'title': '重要度', 'value': alert_data['severity'], 'short': True},
                    {'title': '時刻', 'value': alert_data['timestamp'], 'short': True}
                ]
            }]
        }

        async with aiohttp.ClientSession() as session:
            await session.post(webhook_url, json=slack_payload)
```

## 9. まとめ

この日次バッチ処理システム仕様は以下の要件を満たします：

### 9.1 処理性能要件
- **処理時間**: 2時間以内（深夜1:00-3:00）
- **処理量**: 40万件マッチング + 1万通メール配信
- **メモリ制約**: 8GB以内
- **並列処理**: 最適化された並列実行

### 9.2 品質・信頼性要件
- **障害復旧**: チェックポイント方式で自動復旧
- **監視**: リアルタイムパフォーマンス監視
- **アラート**: Slack/メール通知
- **ログ**: 詳細な実行ログと分析

### 9.3 データモデル整合性
- **完全準拠**: `data-model.md` v2.0.0に完全準拠
- **スコアリング統合**: `scoring-algorithm-spec.md`のアルゴリズムを活用
- **テーブル連携**: 適切な外部キー関係とデータ整合性

### 9.4 技術仕様
- **フレームワーク**: APScheduler 3.10+
- **データベース**: PostgreSQL (Supabase)
- **並列処理**: asyncio + セマフォによる制御
- **AI統合**: GPT-4o-mini (件名生成)

この仕様に基づいて段階的に実装を進めることで、効率的で信頼性の高い日次バッチ処理システムを構築できます。