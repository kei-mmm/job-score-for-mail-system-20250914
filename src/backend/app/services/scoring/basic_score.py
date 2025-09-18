"""
基礎スコア計算ロジック
時給・手数料・企業人気度の3要素による基礎スコア算出
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text
from decimal import Decimal

from app.models.job import Jobs
from app.models.master import PrefectureMaster, CityMaster

logger = logging.getLogger(__name__)

class BasicScoreCalculator:
    """基礎スコア計算クラス"""

    # 設定値
    VALID_EMPLOYMENT_TYPE_CDS = [1, 3, 6, 8]  # アルバイト・パート対象
    MIN_FEE_THRESHOLD = 500  # 最低手数料閾値
    MAX_FEE_THRESHOLD = 5000  # 最高手数料閾値
    DEFAULT_SALARY = 1200  # デフォルト時給

    # 重み付け
    SALARY_WEIGHT = 0.40    # 時給の重み
    FEE_WEIGHT = 0.30       # 手数料の重み
    POPULARITY_WEIGHT = 0.30 # 人気度の重み

    def __init__(self, db: Session):
        self.db = db
        self.area_stats_cache = {}
        self.company_popularity_cache = {}

    def calculate_basic_scores(self, job_ids: List[int]) -> Dict[int, float]:
        """
        複数求人の基礎スコアを一括計算

        Args:
            job_ids: 求人IDのリスト

        Returns:
            {job_id: basic_score} の辞書
        """
        try:
            logger.info(f"基礎スコア計算開始: {len(job_ids)}件")

            # 求人データ取得
            jobs_df = self._fetch_jobs_data(job_ids)
            if jobs_df.empty:
                logger.warning("対象求人データが見つかりません")
                return {}

            # フィルタリング
            filtered_jobs = self._filter_jobs(jobs_df)
            logger.info(f"フィルタ後求人数: {len(filtered_jobs)}件")

            # エリア統計取得
            area_stats = self._get_area_statistics()

            # 企業人気度取得
            company_popularity = self._get_company_popularity()

            # スコア計算
            scores = {}
            for _, job in filtered_jobs.iterrows():
                try:
                    score = self._calculate_single_job_score(
                        job, area_stats, company_popularity
                    )
                    scores[job['job_id']] = score
                except Exception as e:
                    logger.error(f"求人ID {job['job_id']} のスコア計算エラー: {e}")
                    scores[job['job_id']] = 0.0

            logger.info(f"基礎スコア計算完了: {len(scores)}件")
            return scores

        except Exception as e:
            logger.error(f"基礎スコア計算でエラーが発生: {e}")
            return {}

    def _fetch_jobs_data(self, job_ids: List[int]) -> pd.DataFrame:
        """求人データを取得"""
        query = text("""
            SELECT
                j.job_id,
                j.endcl_cd,
                j.min_salary,
                j.max_salary,
                j.fee,
                j.employment_type_cd,
                j.pref_cd,
                j.city_cd,
                j.is_delivery,
                jmr.fee as match_fee,
                jmr.is_delivery as match_is_delivery
            FROM jobs j
            LEFT JOIN jobs_match_raw jmr ON j.job_id = jmr.job_id
            WHERE j.job_id = ANY(:job_ids)
                AND j.del_flg = false
                AND j.disp_flg = true
        """)

        result = self.db.execute(query, {"job_ids": job_ids})
        df = pd.DataFrame(result.fetchall(), columns=result.keys())
        return df

    def _filter_jobs(self, jobs_df: pd.DataFrame) -> pd.DataFrame:
        """求人データをフィルタリング"""
        # employment_type_cdでフィルタ
        filtered = jobs_df[
            jobs_df['employment_type_cd'].isin(self.VALID_EMPLOYMENT_TYPE_CDS)
        ].copy()

        # 手数料でフィルタ（match_feeを優先、なければfeeを使用）
        filtered['effective_fee'] = filtered['match_fee'].fillna(filtered['fee'])
        filtered = filtered[filtered['effective_fee'] > self.MIN_FEE_THRESHOLD]

        # 配信対象フラグでフィルタ
        filtered['effective_is_delivery'] = filtered['match_is_delivery'].fillna(
            filtered['is_delivery']
        )
        filtered = filtered[filtered['effective_is_delivery'] == True]

        return filtered

    def _get_area_statistics(self) -> Dict[Tuple[int, int], Dict]:
        """エリア統計を取得（都道府県・市区町村別）"""
        if self.area_stats_cache:
            return self.area_stats_cache

        try:
            query = text("""
                SELECT
                    pref_cd,
                    city_cd,
                    AVG((min_salary + max_salary) / 2) as avg_salary,
                    STDDEV((min_salary + max_salary) / 2) as std_salary,
                    COUNT(*) as job_count
                FROM jobs j
                LEFT JOIN jobs_match_raw jmr ON j.job_id = jmr.job_id
                WHERE j.del_flg = false
                    AND j.disp_flg = true
                    AND j.employment_type_cd = ANY(:employment_types)
                    AND COALESCE(jmr.fee, j.fee) > :min_fee
                    AND j.min_salary > 0
                    AND j.max_salary > 0
                GROUP BY pref_cd, city_cd
                HAVING COUNT(*) >= 10
            """)

            result = self.db.execute(query, {
                "employment_types": self.VALID_EMPLOYMENT_TYPE_CDS,
                "min_fee": self.MIN_FEE_THRESHOLD
            })

            stats = {}
            for row in result:
                key = (row.pref_cd, row.city_cd)
                stats[key] = {
                    'avg_salary': float(row.avg_salary or self.DEFAULT_SALARY),
                    'std_salary': float(row.std_salary or 100),
                    'job_count': row.job_count
                }

            self.area_stats_cache = stats
            logger.info(f"エリア統計取得完了: {len(stats)}エリア")
            return stats

        except Exception as e:
            logger.error(f"エリア統計取得エラー: {e}")
            return {}

    def _get_company_popularity(self) -> Dict[str, Dict]:
        """企業人気度を取得（360日間のデータ）"""
        if self.company_popularity_cache:
            return self.company_popularity_cache

        try:
            # 360日間の企業別応募率を計算
            query = text("""
                SELECT
                    ua.endcl_cd,
                    COUNT(CASE WHEN ua.action_type = 'viewed' THEN 1 END) as views_360d,
                    COUNT(CASE WHEN ua.action_type = 'applied' THEN 1 END) as applications_360d,
                    COUNT(*) as total_actions
                FROM user_actions ua
                WHERE ua.action_date >= CURRENT_DATE - INTERVAL '360 days'
                    AND ua.endcl_cd IS NOT NULL
                GROUP BY ua.endcl_cd
                HAVING COUNT(CASE WHEN ua.action_type = 'viewed' THEN 1 END) >= 10
            """)

            result = self.db.execute(query)

            popularity = {}
            for row in result:
                popularity[row.endcl_cd] = {
                    'views_360d': row.views_360d,
                    'applications_360d': row.applications_360d,
                    'total_actions': row.total_actions,
                    'application_rate': (
                        row.applications_360d / max(1, row.views_360d)
                    )
                }

            self.company_popularity_cache = popularity
            logger.info(f"企業人気度取得完了: {len(popularity)}社")
            return popularity

        except Exception as e:
            logger.error(f"企業人気度取得エラー: {e}")
            return {}

    def _calculate_single_job_score(
        self,
        job: pd.Series,
        area_stats: Dict,
        company_popularity: Dict
    ) -> float:
        """単一求人の基礎スコア計算"""

        # 手数料が閾値以下の場合は0点
        effective_fee = job.get('effective_fee', job.get('fee', 0))
        if effective_fee <= self.MIN_FEE_THRESHOLD:
            return 0.0

        # 各要素のスコア計算
        salary_score = self._calculate_salary_score(job, area_stats)
        fee_score = self._calculate_fee_score(effective_fee)
        popularity_score = self._calculate_popularity_score(
            job.get('endcl_cd'), company_popularity
        )

        # 加重平均で基礎スコアを計算
        basic_score = (
            salary_score * self.SALARY_WEIGHT +
            fee_score * self.FEE_WEIGHT +
            popularity_score * self.POPULARITY_WEIGHT
        )

        return min(100.0, max(0.0, basic_score))

    def _calculate_salary_score(self, job: pd.Series, area_stats: Dict) -> float:
        """時給スコア計算"""
        try:
            # 平均時給を計算
            min_sal = job.get('min_salary', 0)
            max_sal = job.get('max_salary', 0)

            if min_sal <= 0 or max_sal <= 0:
                return 30.0  # デフォルトスコア

            avg_wage = (min_sal + max_sal) / 2

            # エリア統計を取得
            pref_cd = job.get('pref_cd')
            city_cd = job.get('city_cd')
            area_key = (pref_cd, city_cd)

            if area_key in area_stats:
                area_stat = area_stats[area_key]
                area_avg = area_stat['avg_salary']
                area_std = area_stat['std_salary']

                # z-scoreを計算し、0-100に正規化
                if area_std > 0:
                    z_score = (avg_wage - area_avg) / area_std
                    # z-score -2 to +2 を 0 to 100 にマップ
                    return min(100.0, max(0.0, (z_score + 2) * 25))

            # エリア統計がない場合は全国平均と比較
            national_avg = self.DEFAULT_SALARY
            relative_score = (avg_wage / national_avg) * 50
            return min(100.0, max(0.0, relative_score))

        except Exception as e:
            logger.error(f"時給スコア計算エラー: {e}")
            return 30.0

    def _calculate_fee_score(self, fee: float) -> float:
        """手数料スコア計算"""
        if fee <= self.MIN_FEE_THRESHOLD:
            return 0.0
        elif fee >= self.MAX_FEE_THRESHOLD:
            return 100.0
        else:
            # 500-5000円を0-100にリニアマッピング
            return (fee - self.MIN_FEE_THRESHOLD) / (
                self.MAX_FEE_THRESHOLD - self.MIN_FEE_THRESHOLD
            ) * 100

    def _calculate_popularity_score(
        self,
        endcl_cd: str,
        company_popularity: Dict
    ) -> float:
        """企業人気度スコア計算"""
        if not endcl_cd or endcl_cd not in company_popularity:
            return 30.0  # デフォルト中間スコア

        stats = company_popularity[endcl_cd]
        application_rate = stats.get('application_rate', 0)

        # 応募率に基づくスコア判定
        if application_rate >= 0.15:    # 15%以上
            return 100.0
        elif application_rate >= 0.10:  # 10%以上
            return 80.0
        elif application_rate >= 0.05:  # 5%以上
            return 60.0
        elif application_rate >= 0.02:  # 2%以上
            return 40.0
        else:
            return 20.0

    def clear_cache(self):
        """キャッシュをクリア"""
        self.area_stats_cache.clear()
        self.company_popularity_cache.clear()
        logger.info("基礎スコア計算キャッシュをクリア")