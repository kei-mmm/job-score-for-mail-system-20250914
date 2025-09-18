"""
SEOスコア計算ロジック
Semrushキーワードとのマッチングによるスコア算出
"""

import logging
import pandas as pd
import re
from typing import Dict, List, Optional, Set, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text
from collections import defaultdict

from app.models.keyword import SemrushKeywords

logger = logging.getLogger(__name__)

class SEOScoreCalculator:
    """SEOスコア計算クラス"""

    # 検索対象フィールドと重み
    SEARCH_FIELDS = {
        'application_name': 0.30,      # 求人タイトル
        'job_contents': 0.25,          # 仕事内容
        'job_contents_detail': 0.20,   # 仕事内容詳細
        'company_name': 0.15,          # 企業名
        'welfare': 0.10               # 福利厚生
    }

    # 検索ボリューム重み付け設定
    VOLUME_THRESHOLDS = {
        'high': 10000,      # 高検索ボリューム
        'medium': 1000,     # 中検索ボリューム
        'low': 100         # 低検索ボリューム
    }

    VOLUME_MULTIPLIERS = {
        'high': 1.0,       # 高検索ボリューム倍率
        'medium': 0.7,     # 中検索ボリューム倍率
        'low': 0.4        # 低検索ボリューム倍率
    }

    def __init__(self, db: Session):
        self.db = db
        self.keywords_cache = {}
        self.keyword_patterns_cache = {}

    def calculate_seo_scores(self, job_ids: List[int]) -> Dict[int, float]:
        """
        複数求人のSEOスコアを一括計算

        Args:
            job_ids: 求人IDのリスト

        Returns:
            {job_id: seo_score} の辞書
        """
        try:
            logger.info(f"SEOスコア計算開始: {len(job_ids)}件")

            # 求人データ取得
            jobs_df = self._fetch_jobs_content_data(job_ids)
            if jobs_df.empty:
                logger.warning("対象求人データが見つかりません")
                return {}

            # キーワードデータ取得・準備
            keywords_data = self._get_keywords_data()
            if not keywords_data:
                logger.warning("キーワードデータが見つかりません")
                return {job_id: 0.0 for job_id in job_ids}

            # 正規表現パターン準備
            keyword_patterns = self._prepare_keyword_patterns(keywords_data)

            # スコア計算
            scores = {}
            for _, job in jobs_df.iterrows():
                try:
                    score = self._calculate_single_job_seo_score(
                        job, keywords_data, keyword_patterns
                    )
                    scores[job['job_id']] = score
                except Exception as e:
                    logger.error(f"求人ID {job['job_id']} のSEOスコア計算エラー: {e}")
                    scores[job['job_id']] = 0.0

            logger.info(f"SEOスコア計算完了: {len(scores)}件")
            return scores

        except Exception as e:
            logger.error(f"SEOスコア計算でエラーが発生: {e}")
            return {}

    def _fetch_jobs_content_data(self, job_ids: List[int]) -> pd.DataFrame:
        """求人コンテンツデータを取得"""
        query = text("""
            SELECT
                j.job_id,
                j.application_name,
                j.job_contents,
                j.job_contents_detail,
                j.company_name,
                j.welfare,
                COALESCE(jcr.application_name, j.application_name) as content_application_name,
                COALESCE(jcr.company_name, j.company_name) as content_company_name
            FROM jobs j
            LEFT JOIN jobs_contents_raw jcr ON j.job_id = jcr.job_id
            WHERE j.job_id = ANY(:job_ids)
                AND j.del_flg = false
                AND j.disp_flg = true
        """)

        result = self.db.execute(query, {"job_ids": job_ids})
        df = pd.DataFrame(result.fetchall(), columns=result.keys())
        return df

    def _get_keywords_data(self) -> Dict[int, Dict]:
        """Semrushキーワードデータを取得"""
        if self.keywords_cache:
            return self.keywords_cache

        try:
            query = text("""
                SELECT
                    keyword_id,
                    keyword,
                    search_volume,
                    keyword_difficulty,
                    cpc,
                    competitive_density,
                    trends,
                    serp_features
                FROM semrush_keywords
                WHERE search_volume > 0
                ORDER BY search_volume DESC
            """)

            result = self.db.execute(query)

            keywords_data = {}
            for row in result:
                keywords_data[row.keyword_id] = {
                    'keyword': row.keyword.strip().lower(),
                    'search_volume': row.search_volume,
                    'keyword_difficulty': row.keyword_difficulty or 0,
                    'cpc': float(row.cpc or 0),
                    'competitive_density': row.competitive_density or 0,
                    'trends': row.trends,
                    'serp_features': row.serp_features
                }

            self.keywords_cache = keywords_data
            logger.info(f"キーワードデータ取得完了: {len(keywords_data)}件")
            return keywords_data

        except Exception as e:
            logger.error(f"キーワードデータ取得エラー: {e}")
            return {}

    def _prepare_keyword_patterns(self, keywords_data: Dict) -> Dict[int, re.Pattern]:
        """キーワード検索用の正規表現パターンを準備"""
        if self.keyword_patterns_cache:
            return self.keyword_patterns_cache

        try:
            patterns = {}
            for keyword_id, data in keywords_data.items():
                keyword = data['keyword']
                # 特殊文字をエスケープし、部分一致パターンを作成
                escaped_keyword = re.escape(keyword)
                pattern = re.compile(f'\\b{escaped_keyword}\\b', re.IGNORECASE)
                patterns[keyword_id] = pattern

            self.keyword_patterns_cache = patterns
            logger.info(f"正規表現パターン準備完了: {len(patterns)}件")
            return patterns

        except Exception as e:
            logger.error(f"正規表現パターン準備エラー: {e}")
            return {}

    def _calculate_single_job_seo_score(
        self,
        job: pd.Series,
        keywords_data: Dict,
        keyword_patterns: Dict
    ) -> float:
        """単一求人のSEOスコア計算"""

        try:
            # 各フィールドからテキストを取得
            search_texts = self._extract_search_texts(job)

            # キーワードマッチング
            matched_keywords = self._find_keyword_matches(
                search_texts, keywords_data, keyword_patterns
            )

            if not matched_keywords:
                return 0.0

            # スコア計算
            total_score = 0.0
            for match in matched_keywords:
                keyword_score = self._calculate_keyword_score(
                    match, keywords_data
                )
                total_score += keyword_score

            # 正規化（0-100の範囲）
            normalized_score = min(100.0, total_score)

            return normalized_score

        except Exception as e:
            logger.error(f"SEOスコア計算エラー: {e}")
            return 0.0

    def _extract_search_texts(self, job: pd.Series) -> Dict[str, str]:
        """求人から検索対象テキストを抽出"""
        search_texts = {}

        for field in self.SEARCH_FIELDS.keys():
            text = job.get(field, '')
            # content_系の代替フィールドがある場合は使用
            if field == 'application_name':
                text = job.get('content_application_name', text)
            elif field == 'company_name':
                text = job.get('content_company_name', text)

            # テキストをクリーニング
            clean_text = self._clean_text(text)
            search_texts[field] = clean_text

        return search_texts

    def _clean_text(self, text: str) -> str:
        """テキストのクリーニング"""
        if not text:
            return ''

        # HTML タグ除去
        text = re.sub(r'<[^>]+>', '', str(text))

        # 改行・タブを空白に変換
        text = re.sub(r'[\r\n\t]+', ' ', text)

        # 連続空白を単一空白に
        text = re.sub(r'\s+', ' ', text)

        # 前後の空白を除去
        return text.strip()

    def _find_keyword_matches(
        self,
        search_texts: Dict[str, str],
        keywords_data: Dict,
        keyword_patterns: Dict
    ) -> List[Dict]:
        """テキスト内のキーワードマッチを検索"""

        matches = []
        seen_keywords = set()

        for keyword_id, pattern in keyword_patterns.items():
            keyword_data = keywords_data[keyword_id]
            keyword = keyword_data['keyword']

            # 既にマッチしたキーワードはスキップ
            if keyword in seen_keywords:
                continue

            # 各フィールドでマッチング確認
            field_matches = {}
            total_matches = 0

            for field, text in search_texts.items():
                if text:
                    field_match_count = len(pattern.findall(text))
                    if field_match_count > 0:
                        field_matches[field] = field_match_count
                        total_matches += field_match_count

            if total_matches > 0:
                matches.append({
                    'keyword_id': keyword_id,
                    'keyword': keyword,
                    'field_matches': field_matches,
                    'total_matches': total_matches,
                    'search_volume': keyword_data['search_volume'],
                    'keyword_difficulty': keyword_data['keyword_difficulty'],
                    'cpc': keyword_data['cpc']
                })
                seen_keywords.add(keyword)

        return matches

    def _calculate_keyword_score(self, match: Dict, keywords_data: Dict) -> float:
        """キーワードマッチのスコア計算"""

        base_score = 0.0

        # フィールド別マッチングスコア
        for field, match_count in match['field_matches'].items():
            field_weight = self.SEARCH_FIELDS.get(field, 0.1)
            field_score = match_count * field_weight * 10  # 基本点
            base_score += field_score

        # 検索ボリューム重み付け
        search_volume = match['search_volume']
        volume_multiplier = self._get_volume_multiplier(search_volume)

        # CPCとキーワード難易度による調整
        cpc = match.get('cpc', 0)
        difficulty = match.get('keyword_difficulty', 0)

        # CPC が高いほどスコア上昇（商業価値が高い）
        cpc_bonus = min(2.0, cpc * 0.1)

        # キーワード難易度は中程度（30-70）が最適
        if 30 <= difficulty <= 70:
            difficulty_bonus = 1.2
        elif difficulty < 30:
            difficulty_bonus = 1.0
        else:
            difficulty_bonus = 0.8

        # 最終スコア計算
        final_score = base_score * volume_multiplier * difficulty_bonus + cpc_bonus

        return final_score

    def _get_volume_multiplier(self, search_volume: int) -> float:
        """検索ボリュームに基づく倍率を取得"""
        if search_volume >= self.VOLUME_THRESHOLDS['high']:
            return self.VOLUME_MULTIPLIERS['high']
        elif search_volume >= self.VOLUME_THRESHOLDS['medium']:
            return self.VOLUME_MULTIPLIERS['medium']
        elif search_volume >= self.VOLUME_THRESHOLDS['low']:
            return self.VOLUME_MULTIPLIERS['low']
        else:
            return 0.2  # 最小倍率

    def get_keyword_matches_for_job(self, job_id: int) -> List[Dict]:
        """求人のキーワードマッチ詳細を取得（デバッグ用）"""
        try:
            jobs_df = self._fetch_jobs_content_data([job_id])
            if jobs_df.empty:
                return []

            keywords_data = self._get_keywords_data()
            keyword_patterns = self._prepare_keyword_patterns(keywords_data)

            job = jobs_df.iloc[0]
            search_texts = self._extract_search_texts(job)
            matches = self._find_keyword_matches(
                search_texts, keywords_data, keyword_patterns
            )

            return matches

        except Exception as e:
            logger.error(f"キーワードマッチ取得エラー (job_id: {job_id}): {e}")
            return []

    def clear_cache(self):
        """キャッシュをクリア"""
        self.keywords_cache.clear()
        self.keyword_patterns_cache.clear()
        logger.info("SEOスコア計算キャッシュをクリア")