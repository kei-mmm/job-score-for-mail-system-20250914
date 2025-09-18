"""
スコア統合・正規化ロジック
基礎・SEO・パーソナライズスコアの統合と最終スコア算出
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, UUID
from sqlalchemy.orm import Session
from datetime import datetime
import json

from .basic_score import BasicScoreCalculator
from .seo_score import SEOScoreCalculator
from .personalized_score import PersonalizedScoreCalculator

logger = logging.getLogger(__name__)

class ScoreIntegrator:
    """スコア統合・正規化クラス"""

    # スコア重み設定（合計100%）
    DEFAULT_WEIGHTS = {
        'basic_score': 0.30,        # 基礎スコア30%
        'seo_score': 0.35,          # SEOスコア35%
        'personalized_score': 0.35  # パーソナライズスコア35%
    }

    # ユーザー行動履歴による重み調整
    PERSONALIZATION_ADJUSTMENT = {
        'new_user': {'basic_score': 0.40, 'seo_score': 0.45, 'personalized_score': 0.15},
        'active_user': {'basic_score': 0.25, 'seo_score': 0.30, 'personalized_score': 0.45},
        'experienced_user': {'basic_score': 0.20, 'seo_score': 0.25, 'personalized_score': 0.55}
    }

    # スコア閾値設定
    MIN_FINAL_SCORE = 0.0
    MAX_FINAL_SCORE = 100.0
    SCORE_PRECISION = 2  # 小数点以下桁数

    def __init__(self, db: Session):
        self.db = db
        self.basic_calculator = BasicScoreCalculator(db)
        self.seo_calculator = SEOScoreCalculator(db)
        self.personalized_calculator = PersonalizedScoreCalculator(db)
        self.user_type_cache = {}

    def calculate_integrated_scores(
        self,
        user_id: UUID,
        job_ids: List[int],
        custom_weights: Optional[Dict[str, float]] = None
    ) -> Dict[int, Dict]:
        """
        統合スコア計算

        Args:
            user_id: ユーザーID
            job_ids: 求人IDのリスト
            custom_weights: カスタム重み（オプション）

        Returns:
            {job_id: {
                'final_score': float,
                'basic_score': float,
                'seo_score': float,
                'personalized_score': float,
                'weights_used': dict,
                'normalization_info': dict
            }}
        """
        try:
            logger.info(f"統合スコア計算開始 user_id: {user_id}, jobs: {len(job_ids)}件")

            # ユーザータイプ判定
            user_type = self._determine_user_type(user_id)

            # 重み決定
            weights = custom_weights if custom_weights else self._get_adaptive_weights(user_type)

            # 各スコア計算
            basic_scores = self.basic_calculator.calculate_basic_scores(job_ids)
            seo_scores = self.seo_calculator.calculate_seo_scores(job_ids)
            personalized_scores = self.personalized_calculator.calculate_personalized_scores(
                user_id, job_ids
            )

            # スコア正規化
            normalized_basic = self._normalize_scores(basic_scores, 'basic')
            normalized_seo = self._normalize_scores(seo_scores, 'seo')
            normalized_personalized = self._normalize_scores(personalized_scores, 'personalized')

            # 統合スコア計算
            integrated_scores = {}
            for job_id in job_ids:
                basic = normalized_basic.get(job_id, 0.0)
                seo = normalized_seo.get(job_id, 0.0)
                personalized = normalized_personalized.get(job_id, 0.0)

                # 最終スコア計算
                final_score = (
                    basic * weights['basic_score'] +
                    seo * weights['seo_score'] +
                    personalized * weights['personalized_score']
                )

                # スコア調整とクリッピング
                adjusted_score = self._apply_score_adjustments(
                    final_score, job_id, user_id
                )

                integrated_scores[job_id] = {
                    'final_score': round(
                        max(self.MIN_FINAL_SCORE, min(self.MAX_FINAL_SCORE, adjusted_score)),
                        self.SCORE_PRECISION
                    ),
                    'basic_score': round(basic, self.SCORE_PRECISION),
                    'seo_score': round(seo, self.SCORE_PRECISION),
                    'personalized_score': round(personalized, self.SCORE_PRECISION),
                    'weights_used': weights,
                    'user_type': user_type,
                    'normalization_info': {
                        'basic_original': basic_scores.get(job_id, 0.0),
                        'seo_original': seo_scores.get(job_id, 0.0),
                        'personalized_original': personalized_scores.get(job_id, 0.0)
                    }
                }

            logger.info(f"統合スコア計算完了: {len(integrated_scores)}件")
            return integrated_scores

        except Exception as e:
            logger.error(f"統合スコア計算エラー: {e}")
            # エラー時はデフォルトスコアを返す
            return {
                job_id: {
                    'final_score': 50.0,
                    'basic_score': 50.0,
                    'seo_score': 0.0,
                    'personalized_score': 50.0,
                    'weights_used': self.DEFAULT_WEIGHTS,
                    'user_type': 'unknown',
                    'normalization_info': {}
                }
                for job_id in job_ids
            }

    def _determine_user_type(self, user_id: UUID) -> str:
        """ユーザータイプ判定"""
        if user_id in self.user_type_cache:
            return self.user_type_cache[user_id]

        try:
            from sqlalchemy import text

            # ユーザーの行動統計を取得
            query = text("""
                SELECT
                    up.total_applications,
                    up.profile_updated_at,
                    up.first_application_at,
                    COUNT(ua.action_id) as recent_actions
                FROM user_profiles up
                LEFT JOIN users u ON up.user_id = u.user_id
                LEFT JOIN user_actions ua ON u.user_id = ua.user_id
                    AND ua.action_date >= CURRENT_DATE - INTERVAL '30 days'
                WHERE up.user_id = :user_id
                GROUP BY up.total_applications, up.profile_updated_at, up.first_application_at
            """)

            result = self.db.execute(query, {"user_id": user_id})
            row = result.fetchone()

            if not row:
                user_type = 'new_user'
            else:
                total_applications = row.total_applications or 0
                recent_actions = row.recent_actions or 0

                # ユーザータイプ判定ロジック
                if total_applications == 0:
                    user_type = 'new_user'
                elif total_applications <= 5 and recent_actions <= 10:
                    user_type = 'new_user'
                elif total_applications <= 20 and recent_actions <= 50:
                    user_type = 'active_user'
                else:
                    user_type = 'experienced_user'

            self.user_type_cache[user_id] = user_type
            return user_type

        except Exception as e:
            logger.error(f"ユーザータイプ判定エラー: {e}")
            return 'new_user'

    def _get_adaptive_weights(self, user_type: str) -> Dict[str, float]:
        """ユーザータイプに応じた適応的重み取得"""
        if user_type in self.PERSONALIZATION_ADJUSTMENT:
            return self.PERSONALIZATION_ADJUSTMENT[user_type]
        else:
            return self.DEFAULT_WEIGHTS

    def _normalize_scores(self, scores: Dict[int, float], score_type: str) -> Dict[int, float]:
        """スコア正規化"""
        if not scores:
            return {}

        try:
            score_values = list(scores.values())

            # 統計値計算
            mean_score = np.mean(score_values)
            std_score = np.std(score_values)
            min_score = np.min(score_values)
            max_score = np.max(score_values)

            # 正規化方式選択（スコアタイプに応じて）
            if score_type == 'basic':
                # 基礎スコア: Z-score正規化 + Min-Max正規化
                return self._z_score_normalize(scores, mean_score, std_score)
            elif score_type == 'seo':
                # SEOスコア: Min-Max正規化（0-100スケール維持）
                return self._min_max_normalize(scores, min_score, max_score)
            else:  # personalized
                # パーソナライズスコア: ロバスト正規化
                return self._robust_normalize(scores)

        except Exception as e:
            logger.error(f"スコア正規化エラー ({score_type}): {e}")
            return scores

    def _z_score_normalize(self, scores: Dict[int, float], mean: float, std: float) -> Dict[int, float]:
        """Z-score正規化"""
        if std == 0:
            return scores

        normalized = {}
        for job_id, score in scores.items():
            z_score = (score - mean) / std
            # Z-scoreを0-100に変換（-3σから+3σを0-100にマップ）
            normalized_score = max(0, min(100, (z_score + 3) * (100 / 6)))
            normalized[job_id] = normalized_score

        return normalized

    def _min_max_normalize(self, scores: Dict[int, float], min_val: float, max_val: float) -> Dict[int, float]:
        """Min-Max正規化"""
        if max_val == min_val:
            return {job_id: 50.0 for job_id in scores}

        normalized = {}
        for job_id, score in scores.items():
            normalized_score = ((score - min_val) / (max_val - min_val)) * 100
            normalized[job_id] = normalized_score

        return normalized

    def _robust_normalize(self, scores: Dict[int, float]) -> Dict[int, float]:
        """ロバスト正規化（中央値・四分位範囲使用）"""
        score_values = list(scores.values())

        q25 = np.percentile(score_values, 25)
        q75 = np.percentile(score_values, 75)
        median = np.median(score_values)
        iqr = q75 - q25

        if iqr == 0:
            return scores

        normalized = {}
        for job_id, score in scores.items():
            # IQR正規化
            robust_score = (score - median) / iqr
            # -2から+2を0-100にマップ
            normalized_score = max(0, min(100, (robust_score + 2) * 25))
            normalized[job_id] = normalized_score

        return normalized

    def _apply_score_adjustments(self, final_score: float, job_id: int, user_id: UUID) -> float:
        """最終スコア調整"""
        try:
            adjusted_score = final_score

            # ビジネスルールに基づく調整
            adjustments = self._get_business_rule_adjustments(job_id, user_id)

            for adjustment_type, adjustment_value in adjustments.items():
                if adjustment_type == 'time_decay':
                    # 求人の古さによる減点
                    adjusted_score *= (1 - adjustment_value)
                elif adjustment_type == 'location_bonus':
                    # 地域マッチボーナス
                    adjusted_score += adjustment_value
                elif adjustment_type == 'company_penalty':
                    # 企業ペナルティ
                    adjusted_score *= (1 - adjustment_value)

            return adjusted_score

        except Exception as e:
            logger.error(f"スコア調整エラー: {e}")
            return final_score

    def _get_business_rule_adjustments(self, job_id: int, user_id: UUID) -> Dict[str, float]:
        """ビジネスルール調整の取得"""
        adjustments = {}

        try:
            # 求人の鮮度チェック
            from sqlalchemy import text
            query = text("""
                SELECT
                    j.start_at,
                    j.end_at,
                    j.pref_cd,
                    j.city_cd,
                    j.endcl_cd,
                    up.applied_pref_cds,
                    up.applied_city_cds,
                    up.applied_endcl_cds
                FROM jobs j
                LEFT JOIN user_profiles up ON up.user_id = :user_id
                WHERE j.job_id = :job_id
            """)

            result = self.db.execute(query, {"job_id": job_id, "user_id": user_id})
            row = result.fetchone()

            if row:
                # 時間減衰調整
                if row.start_at:
                    days_old = (datetime.utcnow() - row.start_at.replace(tzinfo=None)).days
                    if days_old > 30:
                        adjustments['time_decay'] = min(0.3, days_old * 0.01)

                # 地域ボーナス
                if row.pref_cd and row.applied_pref_cds:
                    user_prefs = set(str(row.applied_pref_cds).split(','))
                    if str(row.pref_cd) in user_prefs:
                        adjustments['location_bonus'] = 5.0

                # 企業履歴チェック（過去に応募した企業は減点）
                if row.endcl_cd and row.applied_endcl_cds:
                    user_companies = set(str(row.applied_endcl_cds).split(','))
                    if str(row.endcl_cd) in user_companies:
                        adjustments['company_penalty'] = 0.2

        except Exception as e:
            logger.error(f"ビジネスルール調整取得エラー: {e}")

        return adjustments

    def get_score_distribution_stats(self, scores: Dict[int, Dict]) -> Dict:
        """スコア分布統計の取得"""
        try:
            final_scores = [score_info['final_score'] for score_info in scores.values()]
            basic_scores = [score_info['basic_score'] for score_info in scores.values()]
            seo_scores = [score_info['seo_score'] for score_info in scores.values()]
            personalized_scores = [score_info['personalized_score'] for score_info in scores.values()]

            stats = {
                'final_score_stats': {
                    'mean': np.mean(final_scores),
                    'median': np.median(final_scores),
                    'std': np.std(final_scores),
                    'min': np.min(final_scores),
                    'max': np.max(final_scores),
                    'percentiles': {
                        '25th': np.percentile(final_scores, 25),
                        '75th': np.percentile(final_scores, 75),
                        '90th': np.percentile(final_scores, 90)
                    }
                },
                'component_stats': {
                    'basic': {'mean': np.mean(basic_scores), 'std': np.std(basic_scores)},
                    'seo': {'mean': np.mean(seo_scores), 'std': np.std(seo_scores)},
                    'personalized': {'mean': np.mean(personalized_scores), 'std': np.std(personalized_scores)}
                },
                'score_count': len(final_scores)
            }

            return stats

        except Exception as e:
            logger.error(f"スコア分布統計エラー: {e}")
            return {}

    def batch_calculate_scores_for_multiple_users(
        self,
        user_job_pairs: List[Tuple[UUID, List[int]]],
        batch_size: int = 100
    ) -> Dict[UUID, Dict[int, Dict]]:
        """複数ユーザーのバッチスコア計算"""
        try:
            logger.info(f"バッチスコア計算開始: {len(user_job_pairs)}ユーザー")

            results = {}

            for i in range(0, len(user_job_pairs), batch_size):
                batch = user_job_pairs[i:i + batch_size]

                for user_id, job_ids in batch:
                    try:
                        user_scores = self.calculate_integrated_scores(user_id, job_ids)
                        results[user_id] = user_scores
                    except Exception as e:
                        logger.error(f"ユーザー {user_id} のスコア計算エラー: {e}")
                        results[user_id] = {}

                # バッチ間でのメモリ解放
                if i % (batch_size * 10) == 0:
                    self.clear_cache()

            logger.info(f"バッチスコア計算完了: {len(results)}ユーザー")
            return results

        except Exception as e:
            logger.error(f"バッチスコア計算エラー: {e}")
            return {}

    def clear_cache(self):
        """全キャッシュをクリア"""
        self.user_type_cache.clear()
        self.basic_calculator.clear_cache()
        self.seo_calculator.clear_cache()
        self.personalized_calculator.clear_cache()
        logger.info("統合スコア計算キャッシュをクリア")