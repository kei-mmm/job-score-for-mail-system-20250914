"""
基礎スコア計算 - 関数型アプローチ
時給・手数料・企業人気度の3要素による基礎スコア算出

関数型設計原則:
- Pure Functions: 副作用なし、同じ入力に対して同じ出力
- Immutable Data: データの不変性を保持
- Function Composition: 小さな関数の組み合わせ
- Type Safety: 完全な型アノテーション
"""

import logging
from decimal import Decimal
from functools import partial, reduce
from typing import Dict, List, Optional, Tuple, TypedDict, Union

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# 型定義
class JobBasicData(TypedDict):
    """求人基礎データ型"""
    job_id: int
    min_salary: Optional[int]
    max_salary: Optional[int]
    fee: Optional[int]
    pref_cd: Optional[int]
    city_cd: Optional[int]
    endcl_cd: Optional[str]
    employment_type_cd: Optional[int]


class AreaStats(TypedDict):
    """エリア統計型"""
    avg_salary: float
    median_salary: float
    job_count: int


class CompanyPopularity(TypedDict):
    """企業人気度型"""
    endcl_cd: str
    application_count: int
    avg_score: float


class ScoreComponents(TypedDict):
    """スコア構成要素型"""
    salary_score: float
    fee_score: float
    popularity_score: float


class BasicScoreResult(TypedDict):
    """基礎スコア結果型"""
    job_id: int
    basic_score: float
    components: ScoreComponents


# 定数
VALID_EMPLOYMENT_TYPE_CDS = frozenset([1, 3, 6, 8])
MIN_FEE_THRESHOLD = 500
MAX_FEE_THRESHOLD = 5000
DEFAULT_SALARY = 1200

# 重み
SALARY_WEIGHT = 0.40
FEE_WEIGHT = 0.30
POPULARITY_WEIGHT = 0.30


def fetch_job_basic_data(db: Session, job_ids: List[int]) -> List[JobBasicData]:
    """
    求人基礎データ取得

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        求人基礎データリスト
    """
    if not job_ids:
        return []

    query = text("""
        SELECT
            job_id,
            min_salary,
            max_salary,
            fee,
            pref_cd,
            city_cd,
            endcl_cd,
            employment_type_cd
        FROM jobs
        WHERE job_id = ANY(:job_ids)
            AND del_flg = false
            AND disp_flg = true
            AND employment_type_cd = ANY(:valid_types)
            AND COALESCE(fee, 0) >= :min_fee
        ORDER BY job_id
    """)

    result = db.execute(
        query,
        {
            "job_ids": job_ids,
            "valid_types": list(VALID_EMPLOYMENT_TYPE_CDS),
            "min_fee": MIN_FEE_THRESHOLD,
        },
    )

    return [
        JobBasicData(
            job_id=row.job_id,
            min_salary=row.min_salary,
            max_salary=row.max_salary,
            fee=row.fee,
            pref_cd=row.pref_cd,
            city_cd=row.city_cd,
            endcl_cd=row.endcl_cd,
            employment_type_cd=row.employment_type_cd,
        )
        for row in result
    ]


def fetch_area_statistics(db: Session) -> Dict[Tuple[int, int], AreaStats]:
    """
    エリア統計取得

    Args:
        db: データベースセッション

    Returns:
        {(pref_cd, city_cd): AreaStats} 辞書
    """
    query = text("""
        SELECT
            pref_cd,
            city_cd,
            avg_salary,
            median_salary,
            job_count
        FROM area_statistics
        WHERE job_count >= 10
    """)

    result = db.execute(query)

    return {
        (row.pref_cd, row.city_cd): AreaStats(
            avg_salary=float(row.avg_salary or DEFAULT_SALARY),
            median_salary=float(row.median_salary or DEFAULT_SALARY),
            job_count=row.job_count,
        )
        for row in result
    }


def fetch_company_popularity(db: Session) -> Dict[str, CompanyPopularity]:
    """
    企業人気度取得（360日データ + 応募率計算）

    Args:
        db: データベースセッション

    Returns:
        {endcl_cd: CompanyPopularity} 辞書
    """
    query = text("""
        WITH company_stats AS (
            SELECT
                j.endcl_cd,
                COUNT(DISTINCT CASE WHEN ua.action_type = 'view' THEN ua.user_id END) as views_360d,
                COUNT(DISTINCT CASE WHEN ua.action_type = 'apply' THEN ua.user_id END) as applications_360d,
                COUNT(DISTINCT CASE WHEN ua.action_type = 'click' THEN ua.user_id END) as clicks_360d,
                AVG(COALESCE(j.fee, 0)) as avg_fee
            FROM jobs j
            LEFT JOIN user_actions ua ON j.job_id = ua.job_id
                AND ua.created_at >= CURRENT_DATE - INTERVAL '360 days'
            WHERE j.endcl_cd IS NOT NULL
                AND j.is_active = true
            GROUP BY j.endcl_cd
            HAVING COUNT(DISTINCT j.job_id) >= 3  -- 最低3件の求人を持つ企業
        )
        SELECT
            endcl_cd,
            views_360d,
            applications_360d,
            clicks_360d,
            avg_fee,
            CASE
                WHEN views_360d > 0 THEN CAST(applications_360d AS FLOAT) / views_360d
                ELSE 0
            END as application_rate
        FROM company_stats
        WHERE views_360d >= 10  -- 最低10ビューがある企業のみ
    """)

    result = db.execute(query)

    return {
        row.endcl_cd: CompanyPopularity(
            endcl_cd=row.endcl_cd,
            application_count=row.applications_360d,
            avg_score=float(row.application_rate * 100),  # 応募率をスコア化
        )
        for row in result
    }


def calculate_average_salary(job_data: JobBasicData) -> float:
    """
    平均時給計算

    Args:
        job_data: 求人データ

    Returns:
        平均時給
    """
    min_sal = job_data["min_salary"] or 0
    max_sal = job_data["max_salary"] or 0

    if min_sal > 0 and max_sal > 0:
        return (min_sal + max_sal) / 2.0
    elif min_sal > 0:
        return float(min_sal)
    elif max_sal > 0:
        return float(max_sal)
    else:
        return float(DEFAULT_SALARY)


def calculate_salary_score(
    avg_salary: float, area_stats: Dict[Tuple[int, int], AreaStats], job_data: JobBasicData
) -> float:
    """
    時給スコア計算

    Args:
        avg_salary: 平均時給
        area_stats: エリア統計
        job_data: 求人データ

    Returns:
        時給スコア (0-100)
    """
    pref_cd = job_data["pref_cd"]
    city_cd = job_data["city_cd"]

    # エリア平均取得
    area_key = (pref_cd, city_cd) if pref_cd and city_cd else None
    area_avg = (
        area_stats.get(area_key, {}).get("avg_salary", DEFAULT_SALARY)
        if area_key
        else DEFAULT_SALARY
    )

    # 相対スコア計算
    if area_avg > 0:
        relative_score = (avg_salary / area_avg) * 50  # 基準を50点とする
        return max(0.0, min(100.0, relative_score))
    else:
        return 50.0


def calculate_fee_score(fee: Optional[int]) -> float:
    """
    手数料スコア計算

    Args:
        fee: 手数料

    Returns:
        手数料スコア (0-100)
    """
    if not fee or fee < MIN_FEE_THRESHOLD:
        return 0.0

    # 正規化 (500-5000 -> 0-100)
    normalized = (fee - MIN_FEE_THRESHOLD) / (MAX_FEE_THRESHOLD - MIN_FEE_THRESHOLD)
    return max(0.0, min(100.0, normalized * 100))


def calculate_popularity_score(
    endcl_cd: Optional[str], company_popularity: Dict[str, CompanyPopularity]
) -> float:
    """
    企業人気度スコア計算（360日間の応募率ベース）

    Args:
        endcl_cd: 企業コード
        company_popularity: 企業人気度データ

    Returns:
        人気度スコア (0-100)
    """
    if not endcl_cd or endcl_cd not in company_popularity:
        return 30.0  # デフォルト中間スコア

    popularity = company_popularity[endcl_cd]
    application_rate = popularity["avg_score"] / 100.0  # スコアから応募率に戻す

    # 応募率による段階的スコア（answers.mdの仕様に従って）
    if application_rate >= 0.15:  # 15%以上が応募
        return 100.0
    elif application_rate >= 0.10:  # 10%以上
        return 80.0
    elif application_rate >= 0.05:  # 5%以上
        return 60.0
    elif application_rate >= 0.02:  # 2%以上
        return 40.0
    else:
        return 20.0


def calculate_basic_score_for_job(
    job_data: JobBasicData,
    area_stats: Dict[Tuple[int, int], AreaStats],
    company_popularity: Dict[str, CompanyPopularity],
) -> BasicScoreResult:
    """
    単一求人の基礎スコア計算

    Args:
        job_data: 求人データ
        area_stats: エリア統計
        company_popularity: 企業人気度

    Returns:
        基礎スコア結果
    """
    # 各スコア要素計算
    avg_salary = calculate_average_salary(job_data)
    salary_score = calculate_salary_score(avg_salary, area_stats, job_data)
    fee_score = calculate_fee_score(job_data["fee"])
    popularity_score = calculate_popularity_score(
        job_data["endcl_cd"], company_popularity
    )

    # 重み付き総合スコア
    basic_score = (
        salary_score * SALARY_WEIGHT
        + fee_score * FEE_WEIGHT
        + popularity_score * POPULARITY_WEIGHT
    )

    return BasicScoreResult(
        job_id=job_data["job_id"],
        basic_score=round(basic_score, 2),
        components=ScoreComponents(
            salary_score=round(salary_score, 2),
            fee_score=round(fee_score, 2),
            popularity_score=round(popularity_score, 2),
        ),
    )


def calculate_basic_scores_functional(
    db: Session, job_ids: List[int]
) -> Dict[int, float]:
    """
    関数型アプローチによる基礎スコア一括計算

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        {job_id: basic_score} 辞書
    """
    try:
        logger.info(f"関数型基礎スコア計算開始: {len(job_ids)}件")

        if not job_ids:
            return {}

        # データ取得 (Pure Functions)
        job_data_list = fetch_job_basic_data(db, job_ids)
        area_stats = fetch_area_statistics(db)
        company_popularity = fetch_company_popularity(db)

        logger.info(f"求人データ取得: {len(job_data_list)}件")

        # 部分適用でcontext固定
        calculate_score_with_context = partial(
            calculate_basic_score_for_job,
            area_stats=area_stats,
            company_popularity=company_popularity,
        )

        # Map: 各求人にスコア計算適用
        score_results = list(map(calculate_score_with_context, job_data_list))

        # Reduce: 結果を辞書に集約
        def accumulate_scores(
            acc: Dict[int, float], result: BasicScoreResult
        ) -> Dict[int, float]:
            acc[result["job_id"]] = result["basic_score"]
            return acc

        final_scores = reduce(accumulate_scores, score_results, {})

        logger.info(f"関数型基礎スコア計算完了: {len(final_scores)}件")
        return final_scores

    except Exception as e:
        logger.error(f"関数型基礎スコア計算エラー: {e}")
        return {}


def validate_job_data(job_data: JobBasicData) -> bool:
    """
    求人データ妥当性検証

    Args:
        job_data: 求人データ

    Returns:
        妥当性
    """
    return (
        job_data["job_id"] > 0
        and job_data["employment_type_cd"] in VALID_EMPLOYMENT_TYPE_CDS
        and (job_data["fee"] or 0) >= MIN_FEE_THRESHOLD
    )


def filter_valid_jobs(job_data_list: List[JobBasicData]) -> List[JobBasicData]:
    """
    有効求人データフィルタリング

    Args:
        job_data_list: 求人データリスト

    Returns:
        有効な求人データリスト
    """
    return list(filter(validate_job_data, job_data_list))


# 公開API
def calculate_basic_scores(db: Session, job_ids: List[int]) -> Dict[int, float]:
    """
    基礎スコア計算メイン関数

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        基礎スコア辞書
    """
    return calculate_basic_scores_functional(db, job_ids)


# デバッグ・テスト用
def calculate_basic_scores_with_details(
    db: Session, job_ids: List[int]
) -> List[BasicScoreResult]:
    """
    詳細情報付き基礎スコア計算

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        詳細スコア結果リスト
    """
    try:
        if not job_ids:
            return []

        job_data_list = fetch_job_basic_data(db, job_ids)
        valid_jobs = filter_valid_jobs(job_data_list)
        area_stats = fetch_area_statistics(db)
        company_popularity = fetch_company_popularity(db)

        calculate_score_with_context = partial(
            calculate_basic_score_for_job,
            area_stats=area_stats,
            company_popularity=company_popularity,
        )

        return list(map(calculate_score_with_context, valid_jobs))

    except Exception as e:
        logger.error(f"詳細基礎スコア計算エラー: {e}")
        return []