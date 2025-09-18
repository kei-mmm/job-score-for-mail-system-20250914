"""
SEOスコア計算 - 関数型アプローチ
Semrushキーワードマッチングによる検索エンジン最適化スコア算出

関数型設計原則:
- Pure Functions: 副作用なし、パターンマッチングの純粋性
- Immutable Data: キーワードデータの不変性
- Function Composition: マッチング→重み付け→集計の組み合わせ
- Lazy Evaluation: 大量データの効率的処理
"""

import logging
import re
from typing import Dict, List, Optional, TypedDict, Union

from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# 型定義
class KeywordData(TypedDict):
    """キーワードデータ型"""
    keyword: str
    search_volume: int
    competition: float
    suggested_bid: Optional[float]


class JobSEOData(TypedDict):
    """求人SEOデータ型"""
    job_id: int
    application_name: Optional[str]
    job_contents: Optional[str]
    job_contents_detail: Optional[str]
    company_name: Optional[str]
    welfare: Optional[str]


class FieldMatch(TypedDict):
    """フィールドマッチ型"""
    field_name: str
    keyword: str
    search_volume: int
    match_count: int


class SEOScoreResult(TypedDict):
    """SEOスコア結果型"""
    job_id: int
    seo_score: float
    field_scores: Dict[str, float]
    total_matches: int
    top_keywords: List[str]


# 定数
SEARCH_FIELDS = {
    "application_name": 0.30,
    "job_contents": 0.25,
    "job_contents_detail": 0.20,
    "company_name": 0.15,
    "welfare": 0.10,
}

MAX_SEO_SCORE = 100.0
MIN_SEARCH_VOLUME = 100
HIGH_VOLUME_THRESHOLD = 10000


def fetch_keyword_data(db: Session) -> List[KeywordData]:
    """
    Semrushキーワードデータ取得

    Args:
        db: データベースセッション

    Returns:
        キーワードデータリスト
    """
    query = text("""
        SELECT
            keyword,
            search_volume,
            competition,
            suggested_bid
        FROM semrush_keywords
        WHERE search_volume >= :min_volume
            AND keyword IS NOT NULL
            AND LENGTH(keyword) >= 2
        ORDER BY search_volume DESC
    """)

    result = db.execute(query, {"min_volume": MIN_SEARCH_VOLUME})

    return [
        KeywordData(
            keyword=row.keyword.strip(),
            search_volume=row.search_volume,
            competition=float(row.competition or 0),
            suggested_bid=float(row.suggested_bid) if row.suggested_bid else None,
        )
        for row in result
    ]


def fetch_job_seo_data(db: Session, job_ids: List[int]) -> List[JobSEOData]:
    """
    求人SEOデータ取得

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        求人SEOデータリスト
    """
    if not job_ids:
        return []

    query = text("""
        SELECT
            job_id,
            application_name,
            job_contents,
            job_contents_detail,
            company_name,
            welfare
        FROM jobs
        WHERE job_id = ANY(:job_ids)
            AND del_flg = false
            AND disp_flg = true
        ORDER BY job_id
    """)

    result = db.execute(query, {"job_ids": job_ids})

    return [
        JobSEOData(
            job_id=row.job_id,
            application_name=row.application_name,
            job_contents=row.job_contents,
            job_contents_detail=row.job_contents_detail,
            company_name=row.company_name,
            welfare=row.welfare,
        )
        for row in result
    ]


def normalize_text(text: Optional[str]) -> str:
    """
    テキスト正規化

    Args:
        text: 正規化対象テキスト

    Returns:
        正規化済みテキスト
    """
    if not text:
        return ""

    # 全角→半角、大文字→小文字、空白正規化
    normalized = text.strip().lower()
    normalized = re.sub(r"\s+", " ", normalized)
    normalized = re.sub(r"[^\w\s]", "", normalized)

    return normalized


def create_keyword_pattern(keyword: str) -> re.Pattern[str]:
    """
    キーワード検索パターン作成

    Args:
        keyword: キーワード

    Returns:
        正規表現パターン
    """
    # エスケープしてword boundaryで囲む
    escaped = re.escape(keyword.lower())
    pattern = rf"\b{escaped}\b"
    return re.compile(pattern, re.IGNORECASE)


def find_keyword_matches(
    text: str, keyword_data: List[KeywordData]
) -> List[FieldMatch]:
    """
    テキスト内のキーワードマッチ検出

    Args:
        text: 検索対象テキスト
        keyword_data: キーワードデータリスト

    Returns:
        マッチ結果リスト
    """
    if not text:
        return []

    normalized_text = normalize_text(text)
    matches = []

    for keyword_info in keyword_data:
        keyword = keyword_info["keyword"]
        pattern = create_keyword_pattern(keyword)
        match_count = len(pattern.findall(normalized_text))

        if match_count > 0:
            matches.append(
                FieldMatch(
                    field_name="",  # 後で設定
                    keyword=keyword,
                    search_volume=keyword_info["search_volume"],
                    match_count=match_count,
                )
            )

    return matches


def calculate_field_score(
    field_matches: List[FieldMatch], field_weight: float
) -> float:
    """
    フィールドスコア計算

    Args:
        field_matches: フィールドマッチリスト
        field_weight: フィールド重み

    Returns:
        フィールドスコア
    """
    if not field_matches:
        return 0.0

    # 検索ボリュームベースのスコア計算
    def calculate_match_score(match: FieldMatch) -> float:
        volume = match["search_volume"]
        count = match["match_count"]

        # 検索ボリュームによる重み付け
        if volume >= HIGH_VOLUME_THRESHOLD:
            volume_weight = 1.0
        elif volume >= 5000:
            volume_weight = 0.8
        elif volume >= 1000:
            volume_weight = 0.6
        else:
            volume_weight = 0.4

        # マッチ数による加算
        count_bonus = min(count * 0.2, 1.0)

        return volume_weight + count_bonus

    # 各マッチのスコア合計
    total_score = sum(calculate_match_score(match) for match in field_matches)

    # フィールド重み適用
    weighted_score = total_score * field_weight

    return min(weighted_score, MAX_SEO_SCORE * field_weight)


def calculate_seo_score_for_job(
    job_data: JobSEOData, keyword_data: List[KeywordData]
) -> SEOScoreResult:
    """
    単一求人のSEOスコア計算

    Args:
        job_data: 求人SEOデータ
        keyword_data: キーワードデータリスト

    Returns:
        SEOスコア結果
    """
    field_scores = {}
    all_matches = []
    total_match_count = 0

    # 各フィールドでキーワードマッチング
    for field_name, field_weight in SEARCH_FIELDS.items():
        field_text = job_data.get(field_name, "")
        field_matches = find_keyword_matches(field_text, keyword_data)

        # フィールド名設定
        for match in field_matches:
            match["field_name"] = field_name

        field_score = calculate_field_score(field_matches, field_weight)
        field_scores[field_name] = round(field_score, 2)

        all_matches.extend(field_matches)
        total_match_count += sum(match["match_count"] for match in field_matches)

    # 総合SEOスコア
    total_seo_score = sum(field_scores.values())

    # トップキーワード抽出
    top_keywords = extract_top_keywords(all_matches, limit=5)

    return SEOScoreResult(
        job_id=job_data["job_id"],
        seo_score=round(min(total_seo_score, MAX_SEO_SCORE), 2),
        field_scores=field_scores,
        total_matches=total_match_count,
        top_keywords=top_keywords,
    )


def extract_top_keywords(matches: List[FieldMatch], limit: int = 5) -> List[str]:
    """
    トップキーワード抽出

    Args:
        matches: マッチリスト
        limit: 抽出数上限

    Returns:
        トップキーワードリスト
    """
    if not matches:
        return []

    # キーワード別の総合スコア計算
    keyword_scores = {}
    for match in matches:
        keyword = match["keyword"]
        volume = match["search_volume"]
        count = match["match_count"]

        # 重要度スコア = 検索ボリューム × マッチ数
        score = volume * count

        if keyword in keyword_scores:
            keyword_scores[keyword] += score
        else:
            keyword_scores[keyword] = score

    # スコア順でソート
    sorted_keywords = sorted(
        keyword_scores.items(), key=lambda x: x[1], reverse=True
    )

    return [keyword for keyword, _ in sorted_keywords[:limit]]


def calculate_seo_scores_functional(
    db: Session, job_ids: List[int]
) -> Dict[int, float]:
    """
    関数型アプローチによるSEOスコア一括計算

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        {job_id: seo_score} 辞書
    """
    try:
        logger.info(f"関数型SEOスコア計算開始: {len(job_ids)}件")

        if not job_ids:
            return {}

        # データ取得
        job_data_list = fetch_job_seo_data(db, job_ids)
        keyword_data = fetch_keyword_data(db)

        logger.info(f"求人データ: {len(job_data_list)}件, キーワード: {len(keyword_data)}件")

        # 各求人にSEOスコア計算適用
        def calculate_score_with_keywords(job_data: JobSEOData) -> SEOScoreResult:
            return calculate_seo_score_for_job(job_data, keyword_data)

        score_results = list(map(calculate_score_with_keywords, job_data_list))

        # 結果を辞書に集約
        final_scores = {
            result["job_id"]: result["seo_score"] for result in score_results
        }

        logger.info(f"関数型SEOスコア計算完了: {len(final_scores)}件")
        return final_scores

    except Exception as e:
        logger.error(f"関数型SEOスコア計算エラー: {e}")
        return {}


def validate_seo_data(job_data: JobSEOData) -> bool:
    """
    SEOデータ妥当性検証

    Args:
        job_data: SEOデータ

    Returns:
        妥当性
    """
    # 少なくとも1つのフィールドにテキストが存在
    return any(
        job_data.get(field) and len(job_data.get(field, "").strip()) > 0
        for field in SEARCH_FIELDS.keys()
    )


def filter_valid_seo_jobs(job_data_list: List[JobSEOData]) -> List[JobSEOData]:
    """
    有効SEOデータフィルタリング

    Args:
        job_data_list: SEOデータリスト

    Returns:
        有効なSEOデータリスト
    """
    return list(filter(validate_seo_data, job_data_list))


# 公開API
def calculate_seo_scores(db: Session, job_ids: List[int]) -> Dict[int, float]:
    """
    SEOスコア計算メイン関数

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        SEOスコア辞書
    """
    return calculate_seo_scores_functional(db, job_ids)


# デバッグ・テスト用
def calculate_seo_scores_with_details(
    db: Session, job_ids: List[int]
) -> List[SEOScoreResult]:
    """
    詳細情報付きSEOスコア計算

    Args:
        db: データベースセッション
        job_ids: 求人IDリスト

    Returns:
        詳細SEOスコア結果リスト
    """
    try:
        if not job_ids:
            return []

        job_data_list = fetch_job_seo_data(db, job_ids)
        valid_jobs = filter_valid_seo_jobs(job_data_list)
        keyword_data = fetch_keyword_data(db)

        return [
            calculate_seo_score_for_job(job_data, keyword_data)
            for job_data in valid_jobs
        ]

    except Exception as e:
        logger.error(f"詳細SEOスコア計算エラー: {e}")
        return []


def get_keyword_statistics(db: Session) -> Dict[str, Union[int, float]]:
    """
    キーワード統計取得

    Args:
        db: データベースセッション

    Returns:
        統計情報
    """
    try:
        keyword_data = fetch_keyword_data(db)

        if not keyword_data:
            return {"total": 0}

        volumes = [kw["search_volume"] for kw in keyword_data]

        return {
            "total_keywords": len(keyword_data),
            "avg_search_volume": sum(volumes) / len(volumes),
            "max_search_volume": max(volumes),
            "min_search_volume": min(volumes),
            "high_volume_count": sum(1 for v in volumes if v >= HIGH_VOLUME_THRESHOLD),
        }

    except Exception as e:
        logger.error(f"キーワード統計取得エラー: {e}")
        return {"error": str(e)}