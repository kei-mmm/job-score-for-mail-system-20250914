"""
スコア計算バッチ処理
日次での求人スコア（基礎・SEO・エンリッチメント）計算
"""

import logging
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text, and_

from app.services.scoring import (
    BasicScoreCalculator,
    SEOScoreCalculator,
    ScoreIntegrator
)
from app.services.scoring.master_data_integration import MasterDataIntegrator
from app.models.job import Jobs
from app.models.email import JobEnrichment
from ..checkpoint_manager import CheckpointManager

logger = logging.getLogger(__name__)

class ScoringProcessor:
    """スコア計算プロセッサー"""

    def __init__(self, db: Session, checkpoint_manager: CheckpointManager):
        self.db = db
        self.checkpoint = checkpoint_manager

        # スコア計算機初期化
        self.basic_calculator = BasicScoreCalculator(db)
        self.seo_calculator = SEOScoreCalculator(db)
        self.master_integrator = MasterDataIntegrator(db)

        self.scoring_stats = {
            'total_jobs': 0,
            'processed_jobs': 0,
            'basic_scores_calculated': 0,
            'seo_scores_calculated': 0,
            'enrichment_updated': 0,
            'errors': 0,
            'processing_time': 0
        }

    def execute_scoring(self, target_date: Optional[datetime] = None) -> bool:
        """スコア計算実行"""
        try:
            start_time = time.time()
            logger.info("スコア計算処理開始")

            if target_date is None:
                target_date = datetime.now()

            # 対象求人の取得
            target_jobs = self._get_target_jobs(target_date)
            self.scoring_stats['total_jobs'] = len(target_jobs)

            if not target_jobs:
                logger.info("対象求人がありません")
                return True

            logger.info(f"対象求人数: {len(target_jobs)}件")

            # バッチサイズでの分割処理
            batch_size = 5000  # メモリ制約を考慮
            success = True

            for i in range(0, len(target_jobs), batch_size):
                batch_jobs = target_jobs[i:i + batch_size]
                logger.info(f"バッチ処理開始 ({i + 1}-{min(i + batch_size, len(target_jobs))} / {len(target_jobs)})")

                batch_success = self._process_job_batch(batch_jobs)
                if not batch_success:
                    success = False
                    logger.error(f"バッチ処理失敗: {i + 1}-{min(i + batch_size, len(target_jobs))}")
                    break

                # 進捗更新
                self.checkpoint.update_progress(
                    processed_jobs=len(batch_jobs),
                    custom_metrics={
                        'scoring_progress': f"{min(i + batch_size, len(target_jobs))}/{len(target_jobs)}"
                    }
                )

                # メモリクリーンアップ
                if i % (batch_size * 4) == 0:  # 2万件ごと
                    self._cleanup_memory()

            # 処理時間記録
            self.scoring_stats['processing_time'] = time.time() - start_time

            # 統計出力
            self._log_scoring_statistics()

            # 最終メモリクリーンアップ
            self._cleanup_memory()

            return success

        except Exception as e:
            logger.error(f"スコア計算処理エラー: {e}")
            return False

    def _get_target_jobs(self, target_date: datetime) -> List[int]:
        """対象求人IDリスト取得"""
        try:
            # 本日取り込まれた求人 + 過去7日間に更新された求人
            query = text("""
                SELECT DISTINCT j.job_id
                FROM jobs j
                LEFT JOIN job_enrichment je ON j.job_id = je.job_id
                WHERE (
                    j.reg_date >= CURRENT_DATE
                    OR j.mod_date >= CURRENT_DATE - INTERVAL '7 days'
                    OR je.updated_at < CURRENT_DATE - INTERVAL '1 day'
                    OR je.job_id IS NULL
                )
                AND j.del_flg = false
                AND j.disp_flg = true
                AND j.employment_type_cd IN (1, 3, 6, 8)
                AND COALESCE(j.fee, 0) > 500
                ORDER BY j.job_id
            """)

            result = self.db.execute(query)
            job_ids = [row.job_id for row in result]

            logger.info(f"対象求人ID取得完了: {len(job_ids)}件")
            return job_ids

        except Exception as e:
            logger.error(f"対象求人取得エラー: {e}")
            return []

    def _process_job_batch(self, job_ids: List[int]) -> bool:
        """求人バッチ処理"""
        try:
            logger.info(f"求人バッチ処理開始: {len(job_ids)}件")

            # 1. 基礎スコア計算
            basic_scores = self.basic_calculator.calculate_basic_scores(job_ids)
            self.scoring_stats['basic_scores_calculated'] += len(basic_scores)

            # 2. SEOスコア計算
            seo_scores = self.seo_calculator.calculate_seo_scores(job_ids)
            self.scoring_stats['seo_scores_calculated'] += len(seo_scores)

            # 3. ニーズカテゴリ分類
            needs_categories = self._calculate_needs_categories(job_ids)

            # 4. job_enrichment テーブル更新
            enrichment_success = self._update_job_enrichment(
                job_ids, basic_scores, seo_scores, needs_categories
            )

            if enrichment_success:
                self.scoring_stats['processed_jobs'] += len(job_ids)

            return enrichment_success

        except Exception as e:
            logger.error(f"求人バッチ処理エラー: {e}")
            self.scoring_stats['errors'] += len(job_ids)
            return False

    def _calculate_needs_categories(self, job_ids: List[int]) -> Dict[int, List[str]]:
        """ニーズカテゴリ分類"""
        try:
            logger.info(f"ニーズカテゴリ分類開始: {len(job_ids)}件")

            # 求人データ取得
            query = text("""
                SELECT
                    j.job_id,
                    j.application_name,
                    j.job_contents,
                    j.job_contents_detail,
                    j.welfare,
                    j.salary,
                    j.requirement,
                    j.min_salary,
                    j.max_salary,
                    j.inexperience_flg,
                    j.pref_cd,
                    j.city_cd
                FROM jobs j
                WHERE j.job_id = ANY(:job_ids)
            """)

            result = self.db.execute(query, {"job_ids": job_ids})

            needs_categories = {}
            for row in result:
                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'job_contents': row.job_contents,
                    'job_contents_detail': row.job_contents_detail,
                    'welfare': row.welfare,
                    'salary': row.salary,
                    'requirement': row.requirement,
                    'min_salary': row.min_salary,
                    'max_salary': row.max_salary,
                    'inexperience_flg': row.inexperience_flg
                }

                categories = self.master_integrator.categorize_job_by_needs(job_data)
                needs_categories[row.job_id] = categories

            logger.info(f"ニーズカテゴリ分類完了: {len(needs_categories)}件")
            return needs_categories

        except Exception as e:
            logger.error(f"ニーズカテゴリ分類エラー: {e}")
            return {}

    def _update_job_enrichment(
        self,
        job_ids: List[int],
        basic_scores: Dict[int, float],
        seo_scores: Dict[int, float],
        needs_categories: Dict[int, List[str]]
    ) -> bool:
        """job_enrichment テーブル更新"""
        try:
            logger.info(f"job_enrichment更新開始: {len(job_ids)}件")

            updated_count = 0
            error_count = 0

            # 既存のenrichmentレコード取得
            existing_enrichments = {}
            if job_ids:
                existing_query = self.db.query(JobEnrichment).filter(
                    JobEnrichment.job_id.in_(job_ids)
                )
                for enrichment in existing_query:
                    existing_enrichments[enrichment.job_id] = enrichment

            # 各求人のenrichment更新
            for job_id in job_ids:
                try:
                    basic_score = basic_scores.get(job_id, 0.0)
                    seo_score = seo_scores.get(job_id, 0.0)
                    categories = needs_categories.get(job_id, [])

                    if job_id in existing_enrichments:
                        # 既存レコード更新
                        enrichment = existing_enrichments[job_id]
                        enrichment.basic_score = int(basic_score)
                        enrichment.seo_score = int(seo_score)
                        enrichment.needs_categories = categories
                        enrichment.feature_extraction_completed = True
                        enrichment.updated_at = datetime.utcnow()
                    else:
                        # 新規レコード作成
                        enrichment = JobEnrichment(
                            job_id=job_id,
                            basic_score=int(basic_score),
                            seo_score=int(seo_score),
                            needs_categories=categories,
                            feature_extraction_completed=True,
                            created_at=datetime.utcnow(),
                            updated_at=datetime.utcnow()
                        )
                        self.db.add(enrichment)

                    updated_count += 1

                except Exception as e:
                    logger.error(f"job_enrichment個別更新エラー (job_id: {job_id}): {e}")
                    error_count += 1

            # コミット
            self.db.commit()

            self.scoring_stats['enrichment_updated'] += updated_count
            self.scoring_stats['errors'] += error_count

            logger.info(f"job_enrichment更新完了: 成功{updated_count}件, エラー{error_count}件")
            return error_count == 0

        except Exception as e:
            logger.error(f"job_enrichment更新エラー: {e}")
            self.db.rollback()
            return False

    def recalculate_all_scores(self) -> bool:
        """全求人スコア再計算（メンテナンス用）"""
        try:
            logger.info("全求人スコア再計算開始")

            # 全有効求人取得
            query = text("""
                SELECT job_id
                FROM jobs
                WHERE del_flg = false
                    AND disp_flg = true
                    AND employment_type_cd IN (1, 3, 6, 8)
                    AND COALESCE(fee, 0) > 500
                ORDER BY job_id
            """)

            result = self.db.execute(query)
            all_job_ids = [row.job_id for row in result]

            logger.info(f"全求人再計算対象: {len(all_job_ids)}件")

            if not all_job_ids:
                return True

            # バッチ処理
            batch_size = 3000  # 再計算用はより小さなバッチサイズ
            success = True

            for i in range(0, len(all_job_ids), batch_size):
                batch_jobs = all_job_ids[i:i + batch_size]
                logger.info(f"再計算バッチ処理 ({i + 1}-{min(i + batch_size, len(all_job_ids))} / {len(all_job_ids)})")

                batch_success = self._process_job_batch(batch_jobs)
                if not batch_success:
                    success = False
                    logger.error(f"再計算バッチ処理失敗")
                    break

                # 進捗更新
                self.checkpoint.update_progress(
                    processed_jobs=len(batch_jobs),
                    custom_metrics={
                        'recalc_progress': f"{min(i + batch_size, len(all_job_ids))}/{len(all_job_ids)}"
                    }
                )

                # メモリクリーンアップ
                if i % (batch_size * 3) == 0:
                    self._cleanup_memory()

            logger.info(f"全求人スコア再計算完了: 成功={success}")
            return success

        except Exception as e:
            logger.error(f"全求人スコア再計算エラー: {e}")
            return False

    def calculate_area_statistics(self) -> bool:
        """エリア統計計算・更新"""
        try:
            logger.info("エリア統計計算開始")

            # エリア別統計テーブル作成/更新
            query = text("""
                INSERT INTO area_statistics (
                    pref_cd,
                    city_cd,
                    avg_salary,
                    median_salary,
                    min_salary,
                    max_salary,
                    std_salary,
                    job_count,
                    avg_basic_score,
                    avg_seo_score,
                    updated_at
                )
                SELECT
                    j.pref_cd,
                    j.city_cd,
                    AVG((j.min_salary + j.max_salary) / 2.0) as avg_salary,
                    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY (j.min_salary + j.max_salary) / 2.0) as median_salary,
                    MIN(j.min_salary) as min_salary,
                    MAX(j.max_salary) as max_salary,
                    STDDEV((j.min_salary + j.max_salary) / 2.0) as std_salary,
                    COUNT(*) as job_count,
                    AVG(COALESCE(je.basic_score, 0)) as avg_basic_score,
                    AVG(COALESCE(je.seo_score, 0)) as avg_seo_score,
                    NOW() as updated_at
                FROM jobs j
                LEFT JOIN job_enrichment je ON j.job_id = je.job_id
                WHERE j.del_flg = false
                    AND j.disp_flg = true
                    AND j.pref_cd IS NOT NULL
                    AND j.city_cd IS NOT NULL
                    AND j.min_salary > 0
                    AND j.max_salary > 0
                GROUP BY j.pref_cd, j.city_cd
                HAVING COUNT(*) >= 10
                ON CONFLICT (pref_cd, city_cd)
                DO UPDATE SET
                    avg_salary = EXCLUDED.avg_salary,
                    median_salary = EXCLUDED.median_salary,
                    min_salary = EXCLUDED.min_salary,
                    max_salary = EXCLUDED.max_salary,
                    std_salary = EXCLUDED.std_salary,
                    job_count = EXCLUDED.job_count,
                    avg_basic_score = EXCLUDED.avg_basic_score,
                    avg_seo_score = EXCLUDED.avg_seo_score,
                    updated_at = EXCLUDED.updated_at
            """)

            result = self.db.execute(query)
            self.db.commit()

            logger.info(f"エリア統計計算完了: {result.rowcount}件")
            return True

        except Exception as e:
            logger.error(f"エリア統計計算エラー: {e}")
            self.db.rollback()
            return False

    def _cleanup_memory(self):
        """メモリクリーンアップ"""
        try:
            # スコア計算機のキャッシュクリア
            self.basic_calculator.clear_cache()
            self.seo_calculator.clear_cache()
            self.master_integrator.clear_cache()

            # SQLAlchemyセッションクリア
            self.db.expunge_all()

            # ガベージコレクション
            import gc
            gc.collect()

            logger.debug("メモリクリーンアップ実行")

        except Exception as e:
            logger.error(f"メモリクリーンアップエラー: {e}")

    def _log_scoring_statistics(self):
        """スコア計算統計のログ出力"""
        stats = self.scoring_stats

        logger.info("=== スコア計算統計 ===")
        logger.info(f"対象求人数: {stats['total_jobs']}")
        logger.info(f"処理完了求人数: {stats['processed_jobs']}")
        logger.info(f"基礎スコア計算数: {stats['basic_scores_calculated']}")
        logger.info(f"SEOスコア計算数: {stats['seo_scores_calculated']}")
        logger.info(f"エンリッチメント更新数: {stats['enrichment_updated']}")
        logger.info(f"エラー数: {stats['errors']}")
        logger.info(f"処理時間: {stats['processing_time']:.2f}秒")

        if stats['total_jobs'] > 0:
            success_rate = (stats['processed_jobs'] / stats['total_jobs']) * 100
            logger.info(f"成功率: {success_rate:.2f}%")

    def get_scoring_statistics(self) -> Dict:
        """スコア計算統計取得"""
        return self.scoring_stats.copy()

    def verify_scoring_results(self, job_ids: Optional[List[int]] = None) -> Dict:
        """スコア計算結果検証"""
        try:
            if job_ids is None:
                # 直近100件をサンプル検証
                query = text("""
                    SELECT job_id
                    FROM jobs
                    WHERE reg_date >= CURRENT_DATE - INTERVAL '1 day'
                        AND del_flg = false
                    ORDER BY job_id DESC
                    LIMIT 100
                """)
                result = self.db.execute(query)
                job_ids = [row.job_id for row in result]

            if not job_ids:
                return {'status': 'no_data'}

            # enrichmentデータの存在確認
            query = text("""
                SELECT
                    COUNT(*) as total_jobs,
                    COUNT(je.job_id) as enriched_jobs,
                    AVG(je.basic_score) as avg_basic_score,
                    AVG(je.seo_score) as avg_seo_score,
                    COUNT(CASE WHEN je.feature_extraction_completed THEN 1 END) as completed_jobs
                FROM (SELECT UNNEST(:job_ids) as job_id) job_list
                LEFT JOIN job_enrichment je ON job_list.job_id = je.job_id
            """)

            result = self.db.execute(query, {"job_ids": job_ids})
            row = result.fetchone()

            verification_result = {
                'status': 'success',
                'total_jobs': row.total_jobs,
                'enriched_jobs': row.enriched_jobs,
                'completion_rate': (row.enriched_jobs / row.total_jobs * 100) if row.total_jobs > 0 else 0,
                'avg_basic_score': float(row.avg_basic_score or 0),
                'avg_seo_score': float(row.avg_seo_score or 0),
                'feature_completion_rate': (row.completed_jobs / row.total_jobs * 100) if row.total_jobs > 0 else 0
            }

            logger.info(f"スコア計算結果検証: {verification_result}")
            return verification_result

        except Exception as e:
            logger.error(f"スコア計算結果検証エラー: {e}")
            return {'status': 'error', 'error': str(e)}