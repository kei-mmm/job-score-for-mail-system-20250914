"""
マッチング・求人選定処理
40万件のマッチング処理と6セクション40件の求人選定
"""

import logging
import time
from typing import Dict, List, Optional, Tuple, UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, and_
import uuid
import random

from app.services.scoring import ScoreIntegrator
from app.models.user import Users, UserJobMapping
from app.models.email import DailyJobPicks, DailyEmailQueue
from app.models.job import Jobs
from ..checkpoint_manager import CheckpointManager

logger = logging.getLogger(__name__)

class MatchingProcessor:
    """マッチング・求人選定プロセッサー"""

    def __init__(self, db: Session, checkpoint_manager: CheckpointManager):
        self.db = db
        self.checkpoint = checkpoint_manager
        self.score_integrator = ScoreIntegrator(db)

        self.matching_stats = {
            'total_users': 0,
            'processed_users': 0,
            'total_mappings': 0,
            'email_queues_created': 0,
            'errors': 0,
            'processing_time': 0
        }

        # 6セクション構成
        self.section_config = {
            'editorial_picks': {'count': 5, 'priority': 1},
            'top5': {'count': 5, 'priority': 2},
            'regional': {'count': 10, 'priority': 3},
            'nearby': {'count': 8, 'priority': 4},
            'high_income': {'count': 7, 'priority': 5},
            'new': {'count': 5, 'priority': 6}
        }

    def execute_matching_and_selection(self) -> bool:
        """マッチング・選定実行"""
        try:
            start_time = time.time()
            logger.info("マッチング・求人選定処理開始")

            # アクティブユーザー取得
            active_users = self._get_active_users()
            self.matching_stats['total_users'] = len(active_users)

            if not active_users:
                logger.info("対象ユーザーがありません")
                return True

            logger.info(f"対象ユーザー数: {len(active_users)}人")

            # バッチ処理
            batch_size = 50  # マッチングは重い処理なので小さめ
            success = True

            for i in range(0, len(active_users), batch_size):
                batch_users = active_users[i:i + batch_size]
                logger.info(f"マッチング処理バッチ ({i + 1}-{min(i + batch_size, len(active_users))} / {len(active_users)})")

                batch_success = self._process_user_matching_batch(batch_users)
                if not batch_success:
                    success = False
                    break

                # 進捗更新
                self.checkpoint.update_progress(
                    processed_users=len(batch_users),
                    custom_metrics={
                        'matching_progress': f"{min(i + batch_size, len(active_users))}/{len(active_users)}"
                    }
                )

                # メモリクリーンアップ
                if i % (batch_size * 4) == 0:
                    self._cleanup_memory()

            self.matching_stats['processing_time'] = time.time() - start_time
            self._log_matching_statistics()

            return success

        except Exception as e:
            logger.error(f"マッチング・選定処理エラー: {e}")
            return False

    def _get_active_users(self) -> List[str]:
        """アクティブユーザー取得"""
        try:
            query = text("""
                SELECT u.user_id
                FROM users u
                WHERE u.is_active = true
                    AND NOT EXISTS (
                        SELECT 1 FROM daily_email_queue deq
                        WHERE deq.user_id = u.user_id
                            AND deq.delivery_date = CURRENT_DATE
                    )
                ORDER BY u.user_id
            """)

            result = self.db.execute(query)
            user_ids = [str(row.user_id) for row in result]

            return user_ids

        except Exception as e:
            logger.error(f"アクティブユーザー取得エラー: {e}")
            return []

    def _process_user_matching_batch(self, user_ids: List[str]) -> bool:
        """ユーザーマッチングバッチ処理"""
        try:
            for user_id in user_ids:
                try:
                    success = self._process_single_user_matching(user_id)
                    if success:
                        self.matching_stats['processed_users'] += 1
                    else:
                        self.matching_stats['errors'] += 1

                except Exception as e:
                    logger.error(f"個別ユーザーマッチングエラー ({user_id}): {e}")
                    self.matching_stats['errors'] += 1

            return True

        except Exception as e:
            logger.error(f"ユーザーマッチングバッチエラー: {e}")
            return False

    def _process_single_user_matching(self, user_id: str) -> bool:
        """単一ユーザーのマッチング処理"""
        try:
            # 1. 候補求人取得（大量）
            candidate_jobs = self._get_candidate_jobs(user_id)
            if not candidate_jobs:
                logger.debug(f"候補求人なし: {user_id}")
                return True

            # 2. パーソナライズスコア計算
            scores = self.score_integrator.calculate_integrated_scores(
                UUID(user_id), candidate_jobs
            )

            # 3. user_job_mapping 作成
            mappings_created = self._create_user_job_mappings(user_id, scores)
            self.matching_stats['total_mappings'] += mappings_created

            # 4. 40件選定（6セクション）
            selected_jobs = self._select_top_jobs(user_id, scores)

            # 5. メール配信キュー作成
            queue_created = self._create_email_queue(user_id, selected_jobs)
            if queue_created:
                self.matching_stats['email_queues_created'] += 1

            return True

        except Exception as e:
            logger.error(f"単一ユーザーマッチング処理エラー: {e}")
            return False

    def _get_candidate_jobs(self, user_id: str, limit: int = 1000) -> List[int]:
        """候補求人取得"""
        try:
            # ユーザーのプロファイル取得
            profile_query = text("""
                SELECT
                    applied_pref_cds,
                    applied_city_cds,
                    applied_occupation_cd1s,
                    applied_endcl_cds
                FROM user_profiles
                WHERE user_id = :user_id
            """)

            profile_result = self.db.execute(profile_query, {"user_id": user_id})
            profile_row = profile_result.fetchone()

            # 候補求人クエリ構築
            where_conditions = [
                "j.del_flg = false",
                "j.disp_flg = true",
                "j.employment_type_cd IN (1, 3, 6, 8)",
                "COALESCE(j.fee, 0) > 500",
                "j.end_at > NOW()"
            ]

            # 2週間以内に応募した企業は除外
            where_conditions.append("""
                NOT EXISTS (
                    SELECT 1 FROM user_actions ua
                    WHERE ua.user_id = :user_id
                        AND ua.endcl_cd = j.endcl_cd
                        AND ua.action_type = 'applied'
                        AND ua.action_date >= CURRENT_DATE - INTERVAL '14 days'
                )
            """)

            # プロファイル情報による優先度付け
            priority_conditions = []
            if profile_row:
                if profile_row.applied_pref_cds:
                    pref_cds = profile_row.applied_pref_cds.split(',')[:5]  # 上位5個
                    priority_conditions.append(f"j.pref_cd IN ({','.join(pref_cds)})")

                if profile_row.applied_occupation_cd1s:
                    occ_cds = profile_row.applied_occupation_cd1s.split(',')[:3]
                    priority_conditions.append(f"j.occupation_cd1 IN ({','.join(occ_cds)})")

            # クエリ実行
            query = f"""
                SELECT DISTINCT j.job_id
                FROM jobs j
                LEFT JOIN job_enrichment je ON j.job_id = je.job_id
                WHERE {' AND '.join(where_conditions)}
                ORDER BY
                    {(' OR '.join(priority_conditions) + ',') if priority_conditions else ''}
                    COALESCE(je.basic_score, 0) + COALESCE(je.seo_score, 0) DESC,
                    j.reg_date DESC
                LIMIT :limit
            """

            result = self.db.execute(text(query), {"user_id": user_id, "limit": limit})
            job_ids = [row.job_id for row in result]

            logger.debug(f"候補求人取得: {len(job_ids)}件 (user: {user_id})")
            return job_ids

        except Exception as e:
            logger.error(f"候補求人取得エラー: {e}")
            return []

    def _create_user_job_mappings(self, user_id: str, scores: Dict[int, Dict]) -> int:
        """user_job_mapping 作成"""
        try:
            mapping_date = datetime.now().date()
            created_count = 0

            # 既存マッピングをクリア
            self.db.query(UserJobMapping).filter(
                UserJobMapping.user_id == user_id,
                UserJobMapping.mapping_date == mapping_date
            ).delete()

            # 新規マッピング作成（スコア順）
            sorted_jobs = sorted(
                scores.items(),
                key=lambda x: x[1]['final_score'],
                reverse=True
            )

            for rank, (job_id, score_info) in enumerate(sorted_jobs[:200], 1):  # 上位200件のみ保存
                mapping = UserJobMapping(
                    mapping_id=uuid.uuid4(),
                    user_id=UUID(user_id),
                    job_id=job_id,
                    mapping_date=mapping_date,
                    personalized_score=int(score_info['final_score']),
                    rank_in_user=rank,
                    is_selected=False,
                    match_details={
                        'basic_score': score_info['basic_score'],
                        'seo_score': score_info['seo_score'],
                        'personalized_score': score_info['personalized_score'],
                        'weights_used': score_info['weights_used']
                    }
                )

                self.db.add(mapping)
                created_count += 1

            self.db.commit()

            logger.debug(f"マッピング作成完了: {created_count}件 (user: {user_id})")
            return created_count

        except Exception as e:
            logger.error(f"user_job_mapping作成エラー: {e}")
            self.db.rollback()
            return 0

    def _select_top_jobs(self, user_id: str, scores: Dict[int, Dict]) -> Dict[str, List[Dict]]:
        """40件求人選定（6セクション）"""
        try:
            selected_jobs = {
                'editorial_picks': [],
                'top5': [],
                'regional': [],
                'nearby': [],
                'high_income': [],
                'new': []
            }

            # 求人情報を取得
            job_ids = list(scores.keys())
            jobs_info = self._get_jobs_detailed_info(job_ids)

            # 各セクションの選定
            used_job_ids = set()

            # 1. 編集部おすすめ（fee × クリック数上位）
            editorial_picks = self._select_editorial_picks(user_id, scores, jobs_info, 5)
            selected_jobs['editorial_picks'] = editorial_picks
            used_job_ids.update([job['job_id'] for job in editorial_picks])

            # 2. パーソナライズTOP5
            top5 = self._select_personalized_top5(scores, jobs_info, used_job_ids, 5)
            selected_jobs['top5'] = top5
            used_job_ids.update([job['job_id'] for job in top5])

            # 3. 地域別（都道府県）
            regional = self._select_regional_jobs(user_id, scores, jobs_info, used_job_ids, 10)
            selected_jobs['regional'] = regional
            used_job_ids.update([job['job_id'] for job in regional])

            # 4. 近隣（市区町村）
            nearby = self._select_nearby_jobs(user_id, scores, jobs_info, used_job_ids, 8)
            selected_jobs['nearby'] = nearby
            used_job_ids.update([job['job_id'] for job in nearby])

            # 5. 高収入・日払い
            high_income = self._select_high_income_jobs(scores, jobs_info, used_job_ids, 7)
            selected_jobs['high_income'] = high_income
            used_job_ids.update([job['job_id'] for job in high_income])

            # 6. 新着
            new_jobs = self._select_new_jobs(scores, jobs_info, used_job_ids, 5)
            selected_jobs['new'] = new_jobs

            # 不足分の補充
            total_selected = sum(len(jobs) for jobs in selected_jobs.values())
            if total_selected < 40:
                remaining = self._fill_remaining_slots(scores, jobs_info, used_job_ids, 40 - total_selected)
                selected_jobs['additional'] = remaining

            return selected_jobs

        except Exception as e:
            logger.error(f"求人選定エラー: {e}")
            return {}

    def _get_jobs_detailed_info(self, job_ids: List[int]) -> Dict[int, Dict]:
        """求人詳細情報取得"""
        try:
            if not job_ids:
                return {}

            query = text("""
                SELECT
                    j.job_id,
                    j.application_name,
                    j.company_name,
                    j.salary,
                    j.min_salary,
                    j.max_salary,
                    j.area,
                    j.pref_cd,
                    j.city_cd,
                    j.fee,
                    j.reg_date,
                    j.endcl_cd,
                    je.basic_score,
                    je.seo_score,
                    je.needs_categories
                FROM jobs j
                LEFT JOIN job_enrichment je ON j.job_id = je.job_id
                WHERE j.job_id = ANY(:job_ids)
            """)

            result = self.db.execute(query, {"job_ids": job_ids})

            jobs_info = {}
            for row in result:
                jobs_info[row.job_id] = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': row.salary,
                    'min_salary': row.min_salary or 0,
                    'max_salary': row.max_salary or 0,
                    'area': row.area,
                    'pref_cd': row.pref_cd,
                    'city_cd': row.city_cd,
                    'fee': row.fee or 0,
                    'reg_date': row.reg_date,
                    'endcl_cd': row.endcl_cd,
                    'basic_score': row.basic_score or 0,
                    'seo_score': row.seo_score or 0,
                    'needs_categories': row.needs_categories or []
                }

            return jobs_info

        except Exception as e:
            logger.error(f"求人詳細情報取得エラー: {e}")
            return {}

    def _select_editorial_picks(self, user_id: str, scores: Dict, jobs_info: Dict, count: int) -> List[Dict]:
        """編集部おすすめ選定"""
        try:
            # fee × クリック数でソート（簡略化）
            candidates = []
            for job_id, score_info in scores.items():
                job_info = jobs_info.get(job_id, {})
                fee = job_info.get('fee', 0)
                # クリック数の代わりに基礎スコア使用
                click_count = job_info.get('basic_score', 0)
                editorial_score = fee * max(click_count, 1)

                candidates.append((job_id, editorial_score, job_info))

            # 上位選定
            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"編集部おすすめ選定エラー: {e}")
            return []

    def _select_personalized_top5(self, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """パーソナライズTOP5選定"""
        try:
            candidates = [
                (job_id, score_info['final_score'], jobs_info.get(job_id, {}))
                for job_id, score_info in scores.items()
                if job_id not in used_ids
            ]

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"TOP5選定エラー: {e}")
            return []

    def _select_regional_jobs(self, user_id: str, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """地域別求人選定"""
        try:
            # ユーザーの都道府県取得
            user_prefs = self._get_user_preferred_prefs(user_id)
            if not user_prefs:
                return []

            candidates = []
            for job_id, score_info in scores.items():
                if job_id in used_ids:
                    continue

                job_info = jobs_info.get(job_id, {})
                if job_info.get('pref_cd') in user_prefs:
                    candidates.append((job_id, score_info['final_score'], job_info))

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"地域別選定エラー: {e}")
            return []

    def _select_nearby_jobs(self, user_id: str, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """近隣求人選定"""
        try:
            # ユーザーの市区町村取得
            user_cities = self._get_user_preferred_cities(user_id)
            if not user_cities:
                return []

            candidates = []
            for job_id, score_info in scores.items():
                if job_id in used_ids:
                    continue

                job_info = jobs_info.get(job_id, {})
                if job_info.get('city_cd') in user_cities:
                    candidates.append((job_id, score_info['final_score'], job_info))

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"近隣選定エラー: {e}")
            return []

    def _select_high_income_jobs(self, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """高収入・日払い選定"""
        try:
            candidates = []
            for job_id, score_info in scores.items():
                if job_id in used_ids:
                    continue

                job_info = jobs_info.get(job_id, {})
                needs_categories = job_info.get('needs_categories', [])

                # 高収入または日払いフラグ
                is_high_income = 'high_salary' in needs_categories
                is_daily_payment = 'daily_payment' in needs_categories

                if is_high_income or is_daily_payment:
                    # 高収入求人を優先
                    priority_score = score_info['final_score']
                    if is_high_income:
                        priority_score += 10

                    candidates.append((job_id, priority_score, job_info))

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"高収入選定エラー: {e}")
            return []

    def _select_new_jobs(self, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """新着求人選定"""
        try:
            week_ago = datetime.now() - timedelta(days=7)

            candidates = []
            for job_id, score_info in scores.items():
                if job_id in used_ids:
                    continue

                job_info = jobs_info.get(job_id, {})
                reg_date = job_info.get('reg_date')

                if reg_date and reg_date >= week_ago:
                    candidates.append((job_id, score_info['final_score'], job_info))

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"新着選定エラー: {e}")
            return []

    def _fill_remaining_slots(self, scores: Dict, jobs_info: Dict, used_ids: set, count: int) -> List[Dict]:
        """残りスロット補充"""
        try:
            candidates = [
                (job_id, score_info['final_score'], jobs_info.get(job_id, {}))
                for job_id, score_info in scores.items()
                if job_id not in used_ids
            ]

            candidates.sort(key=lambda x: x[1], reverse=True)
            selected = []

            for job_id, _, job_info in candidates[:count]:
                selected.append(self._format_job_for_email(job_id, job_info))

            return selected

        except Exception as e:
            logger.error(f"残りスロット補充エラー: {e}")
            return []

    def _format_job_for_email(self, job_id: int, job_info: Dict) -> Dict:
        """メール用求人フォーマット"""
        return {
            'job_id': job_id,
            'application_name': job_info.get('application_name', ''),
            'company_name': job_info.get('company_name', ''),
            'salary': job_info.get('salary', ''),
            'area': job_info.get('area', ''),
            'features': ', '.join(job_info.get('needs_categories', [])[:3])
        }

    def _create_email_queue(self, user_id: str, selected_jobs: Dict) -> bool:
        """メール配信キュー作成"""
        try:
            # ユーザー情報取得
            user_info = self._get_user_info(user_id)
            if not user_info:
                return False

            # キュー作成
            queue = DailyEmailQueue(
                queue_id=uuid.uuid4(),
                user_id=UUID(user_id),
                delivery_date=datetime.now().date(),
                user_name=user_info.get('name', 'ユーザー'),
                user_location=user_info.get('location', ''),
                email_subject=None,  # 後で生成
                email_catchphrase='あなたにぴったりの求人をご紹介',
                email_intro='今週のおすすめ求人情報をお届けします。',
                top5_jobs=selected_jobs.get('top5', []),
                area_top10_jobs=selected_jobs.get('regional', []),
                local_top10_jobs=selected_jobs.get('nearby', []),
                special_jobs=selected_jobs.get('high_income', []),
                total_job_count=sum(len(jobs) for jobs in selected_jobs.values()),
                mypage_url=f'/mypage/{user_id}',
                unsubscribe_url=f'/unsubscribe/{user_id}',
                delivery_status='pending',
                delivery_metadata={
                    'sections': {
                        section: len(jobs) for section, jobs in selected_jobs.items()
                    }
                }
            )

            self.db.add(queue)
            self.db.commit()

            return True

        except Exception as e:
            logger.error(f"メールキュー作成エラー: {e}")
            self.db.rollback()
            return False

    def _get_user_info(self, user_id: str) -> Optional[Dict]:
        """ユーザー情報取得"""
        try:
            query = text("""
                SELECT
                    u.email,
                    up.applied_pref_cds,
                    up.applied_city_cds
                FROM users u
                LEFT JOIN user_profiles up ON u.user_id = up.user_id
                WHERE u.user_id = :user_id
            """)

            result = self.db.execute(query, {"user_id": user_id})
            row = result.fetchone()

            if not row:
                return None

            # 地域名推定
            location = "関東エリア"  # デフォルト
            if row.applied_pref_cds:
                # 簡略化: 最初の都道府県コードから地域名を推定
                pass

            return {
                'email': row.email,
                'name': row.email.split('@')[0] if row.email else 'ユーザー',
                'location': location
            }

        except Exception as e:
            logger.error(f"ユーザー情報取得エラー: {e}")
            return None

    def _get_user_preferred_prefs(self, user_id: str) -> List[int]:
        """ユーザー好み都道府県取得"""
        try:
            query = text("""
                SELECT applied_pref_cds
                FROM user_profiles
                WHERE user_id = :user_id
            """)

            result = self.db.execute(query, {"user_id": user_id})
            row = result.fetchone()

            if not row or not row.applied_pref_cds:
                return []

            pref_cds = row.applied_pref_cds.split(',')
            return [int(cd) for cd in pref_cds[:3] if cd.isdigit()]

        except Exception as e:
            logger.error(f"ユーザー好み都道府県取得エラー: {e}")
            return []

    def _get_user_preferred_cities(self, user_id: str) -> List[int]:
        """ユーザー好み市区町村取得"""
        try:
            query = text("""
                SELECT applied_city_cds
                FROM user_profiles
                WHERE user_id = :user_id
            """)

            result = self.db.execute(query, {"user_id": user_id})
            row = result.fetchone()

            if not row or not row.applied_city_cds:
                return []

            city_cds = row.applied_city_cds.split(',')
            return [int(cd) for cd in city_cds[:5] if cd.isdigit()]

        except Exception as e:
            logger.error(f"ユーザー好み市区町村取得エラー: {e}")
            return []

    def _cleanup_memory(self):
        """メモリクリーンアップ"""
        try:
            self.score_integrator.clear_cache()
            self.db.expunge_all()

            import gc
            gc.collect()

        except Exception as e:
            logger.error(f"メモリクリーンアップエラー: {e}")

    def _log_matching_statistics(self):
        """マッチング統計のログ出力"""
        stats = self.matching_stats
        logger.info("=== マッチング・選定統計 ===")
        logger.info(f"対象ユーザー数: {stats['total_users']}")
        logger.info(f"処理完了ユーザー数: {stats['processed_users']}")
        logger.info(f"総マッピング数: {stats['total_mappings']}")
        logger.info(f"メールキュー作成数: {stats['email_queues_created']}")
        logger.info(f"エラー数: {stats['errors']}")
        logger.info(f"処理時間: {stats['processing_time']:.2f}秒")

    def get_matching_statistics(self) -> Dict:
        """マッチング統計取得"""
        return self.matching_stats.copy()