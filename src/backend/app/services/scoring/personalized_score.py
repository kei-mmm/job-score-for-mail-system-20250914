"""
パーソナライズスコア計算ロジック
協調フィルタリング（implicit ALS）による個人最適化スコア算出
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, UUID
from sqlalchemy.orm import Session
from sqlalchemy import text
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity
from collections import defaultdict
import pickle
import os
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class PersonalizedScoreCalculator:
    """パーソナライズスコア計算クラス"""

    # 設定値
    MIN_APPLICATIONS_FOR_PERSONALIZATION = 3  # パーソナライズ最小応募数
    SIMILARITY_THRESHOLD = 0.1  # 類似度閾値
    MAX_SIMILAR_USERS = 50     # 最大類似ユーザー数
    DAYS_FOR_BEHAVIOR_ANALYSIS = 180  # 行動分析期間（日）

    # アクション重み
    ACTION_WEIGHTS = {
        'viewed': 1.0,      # 閲覧
        'saved': 2.0,       # 保存
        'applied': 5.0,     # 応募
        'clicked': 1.5      # クリック
    }

    # 特徴量重み
    FEATURE_WEIGHTS = {
        'occupation_cd1': 0.25,     # 職種大分類
        'occupation_cd2': 0.20,     # 職種中分類
        'pref_cd': 0.15,           # 都道府県
        'city_cd': 0.10,           # 市区町村
        'salary_range': 0.15,      # 給与レンジ
        'employment_type_cd': 0.10, # 雇用形態
        'feature_codes': 0.05      # 特徴コード
    }

    def __init__(self, db: Session):
        self.db = db
        self.user_item_matrix = None
        self.user_similarity_matrix = None
        self.user_profiles_cache = {}
        self.job_features_cache = {}
        self.model_cache_path = "/tmp/personalized_model_cache.pkl"

    def calculate_personalized_scores(
        self,
        user_id: UUID,
        job_ids: List[int]
    ) -> Dict[int, float]:
        """
        特定ユーザーに対する求人のパーソナライズスコア計算

        Args:
            user_id: ユーザーID
            job_ids: 求人IDのリスト

        Returns:
            {job_id: personalized_score} の辞書
        """
        try:
            logger.info(f"パーソナライズスコア計算開始 user_id: {user_id}, jobs: {len(job_ids)}件")

            # ユーザーの行動履歴チェック
            user_behavior = self._get_user_behavior(user_id)
            if len(user_behavior) < self.MIN_APPLICATIONS_FOR_PERSONALIZATION:
                # 行動履歴不足の場合はコンテンツベースフィルタリング
                return self._calculate_content_based_scores(user_id, job_ids)

            # 協調フィルタリング用データ準備
            if not self._prepare_collaborative_filtering_data():
                # データ準備失敗時はコンテンツベースにフォールバック
                return self._calculate_content_based_scores(user_id, job_ids)

            # 協調フィルタリングスコア計算
            collaborative_scores = self._calculate_collaborative_filtering_scores(
                user_id, job_ids
            )

            # コンテンツベーススコア計算
            content_scores = self._calculate_content_based_scores(user_id, job_ids)

            # ハイブリッドスコア計算（協調70%、コンテンツ30%）
            hybrid_scores = {}
            for job_id in job_ids:
                collab_score = collaborative_scores.get(job_id, 0.0)
                content_score = content_scores.get(job_id, 0.0)
                hybrid_score = collab_score * 0.7 + content_score * 0.3
                hybrid_scores[job_id] = min(100.0, max(0.0, hybrid_score))

            logger.info(f"パーソナライズスコア計算完了: {len(hybrid_scores)}件")
            return hybrid_scores

        except Exception as e:
            logger.error(f"パーソナライズスコア計算エラー: {e}")
            # エラー時はデフォルトスコアを返す
            return {job_id: 50.0 for job_id in job_ids}

    def _get_user_behavior(self, user_id: UUID) -> List[Dict]:
        """ユーザーの行動履歴を取得"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=self.DAYS_FOR_BEHAVIOR_ANALYSIS)

            query = text("""
                SELECT
                    ua.job_id,
                    ua.action_type,
                    ua.action_date,
                    ua.pref_cd,
                    ua.city_cd,
                    ua.occupation_cd1,
                    ua.occupation_cd2,
                    ua.employment_type_cd,
                    ua.min_salary,
                    ua.max_salary,
                    ua.feature_codes
                FROM user_actions ua
                WHERE ua.user_id = :user_id
                    AND ua.action_date >= :cutoff_date
                ORDER BY ua.action_date DESC
            """)

            result = self.db.execute(query, {
                "user_id": user_id,
                "cutoff_date": cutoff_date
            })

            behaviors = []
            for row in result:
                behaviors.append({
                    'job_id': row.job_id,
                    'action_type': row.action_type,
                    'action_date': row.action_date,
                    'pref_cd': row.pref_cd,
                    'city_cd': row.city_cd,
                    'occupation_cd1': row.occupation_cd1,
                    'occupation_cd2': row.occupation_cd2,
                    'employment_type_cd': row.employment_type_cd,
                    'min_salary': row.min_salary,
                    'max_salary': row.max_salary,
                    'feature_codes': row.feature_codes
                })

            return behaviors

        except Exception as e:
            logger.error(f"ユーザー行動履歴取得エラー: {e}")
            return []

    def _prepare_collaborative_filtering_data(self) -> bool:
        """協調フィルタリング用のユーザー・アイテム行列を準備"""
        try:
            # キャッシュから読み込み試行
            if self._load_model_cache():
                return True

            logger.info("協調フィルタリングデータを準備中...")

            # ユーザー・求人間のインタラクションデータ取得
            cutoff_date = datetime.utcnow() - timedelta(days=self.DAYS_FOR_BEHAVIOR_ANALYSIS)

            query = text("""
                SELECT
                    ua.user_id,
                    ua.job_id,
                    ua.action_type,
                    COUNT(*) as action_count
                FROM user_actions ua
                WHERE ua.action_date >= :cutoff_date
                    AND ua.action_type IN ('viewed', 'saved', 'applied', 'clicked')
                GROUP BY ua.user_id, ua.job_id, ua.action_type
            """)

            result = self.db.execute(query, {"cutoff_date": cutoff_date})
            interactions_df = pd.DataFrame(result.fetchall(), columns=result.keys())

            if interactions_df.empty:
                logger.warning("インタラクションデータが不足しています")
                return False

            # 重み付きスコア計算
            interactions_df['weighted_score'] = interactions_df.apply(
                lambda row: self.ACTION_WEIGHTS.get(row['action_type'], 1.0) * row['action_count'],
                axis=1
            )

            # ユーザー・求人別にスコアを集計
            user_job_scores = interactions_df.groupby(['user_id', 'job_id'])['weighted_score'].sum().reset_index()

            # ユーザー・求人のマッピング作成
            users = user_job_scores['user_id'].unique()
            jobs = user_job_scores['job_id'].unique()

            user_to_idx = {user: idx for idx, user in enumerate(users)}
            job_to_idx = {job: idx for idx, job in enumerate(jobs)}

            # スパース行列作成
            rows = [user_to_idx[user] for user in user_job_scores['user_id']]
            cols = [job_to_idx[job] for job in user_job_scores['job_id']]
            data = user_job_scores['weighted_score'].values

            self.user_item_matrix = csr_matrix(
                (data, (rows, cols)),
                shape=(len(users), len(jobs))
            )

            # ユーザー間類似度行列計算（コサイン類似度）
            self.user_similarity_matrix = cosine_similarity(self.user_item_matrix)

            # キャッシュ保存
            self._save_model_cache(user_to_idx, job_to_idx)

            logger.info(f"協調フィルタリングデータ準備完了: {len(users)}ユーザー, {len(jobs)}求人")
            return True

        except Exception as e:
            logger.error(f"協調フィルタリングデータ準備エラー: {e}")
            return False

    def _calculate_collaborative_filtering_scores(
        self,
        user_id: UUID,
        job_ids: List[int]
    ) -> Dict[int, float]:
        """協調フィルタリングによるスコア計算"""
        try:
            # ユーザーの類似ユーザーを取得
            similar_users = self._find_similar_users(user_id)
            if not similar_users:
                return {job_id: 0.0 for job_id in job_ids}

            # 各求人に対するスコア計算
            scores = {}
            for job_id in job_ids:
                score = self._predict_rating_for_job(user_id, job_id, similar_users)
                scores[job_id] = score

            return scores

        except Exception as e:
            logger.error(f"協調フィルタリングスコア計算エラー: {e}")
            return {job_id: 0.0 for job_id in job_ids}

    def _find_similar_users(self, user_id: UUID) -> List[Tuple[UUID, float]]:
        """類似ユーザーを検索"""
        try:
            # 類似度の高いユーザーを検索するロジック
            # 実装を簡素化し、ユーザープロファイルベースの類似度を使用

            target_profile = self._get_user_profile_features(user_id)
            if not target_profile:
                return []

            # 他のアクティブユーザーとの類似度計算
            query = text("""
                SELECT DISTINCT ua.user_id
                FROM user_actions ua
                WHERE ua.user_id != :user_id
                    AND ua.action_date >= :cutoff_date
                LIMIT 1000
            """)

            cutoff_date = datetime.utcnow() - timedelta(days=self.DAYS_FOR_BEHAVIOR_ANALYSIS)
            result = self.db.execute(query, {
                "user_id": user_id,
                "cutoff_date": cutoff_date
            })

            similar_users = []
            for row in result:
                other_user_id = row.user_id
                other_profile = self._get_user_profile_features(other_user_id)
                if other_profile:
                    similarity = self._calculate_profile_similarity(target_profile, other_profile)
                    if similarity > self.SIMILARITY_THRESHOLD:
                        similar_users.append((other_user_id, similarity))

            # 類似度順でソート
            similar_users.sort(key=lambda x: x[1], reverse=True)
            return similar_users[:self.MAX_SIMILAR_USERS]

        except Exception as e:
            logger.error(f"類似ユーザー検索エラー: {e}")
            return []

    def _get_user_profile_features(self, user_id: UUID) -> Optional[Dict]:
        """ユーザープロファイル特徴量を取得"""
        if user_id in self.user_profiles_cache:
            return self.user_profiles_cache[user_id]

        try:
            query = text("""
                SELECT
                    up.applied_pref_cds,
                    up.applied_city_cds,
                    up.applied_occupation_cd1s,
                    up.applied_occupation_cd2s,
                    up.applied_employment_type_cds,
                    up.applied_salary_stats,
                    up.applied_feature_codes,
                    up.total_applications,
                    up.avg_applied_score
                FROM user_profiles up
                WHERE up.user_id = :user_id
            """)

            result = self.db.execute(query, {"user_id": user_id})
            row = result.fetchone()

            if not row:
                return None

            profile = {
                'applied_pref_cds': self._parse_comma_separated(row.applied_pref_cds),
                'applied_city_cds': self._parse_comma_separated(row.applied_city_cds),
                'applied_occupation_cd1s': self._parse_comma_separated(row.applied_occupation_cd1s),
                'applied_occupation_cd2s': self._parse_comma_separated(row.applied_occupation_cd2s),
                'applied_employment_type_cds': self._parse_comma_separated(row.applied_employment_type_cds),
                'applied_salary_stats': row.applied_salary_stats or {},
                'applied_feature_codes': self._parse_comma_separated(row.applied_feature_codes),
                'total_applications': row.total_applications or 0,
                'avg_applied_score': float(row.avg_applied_score or 0)
            }

            self.user_profiles_cache[user_id] = profile
            return profile

        except Exception as e:
            logger.error(f"ユーザープロファイル取得エラー: {e}")
            return None

    def _calculate_profile_similarity(self, profile1: Dict, profile2: Dict) -> float:
        """ユーザープロファイル間の類似度計算"""
        try:
            similarity_scores = []

            # 職種類似度
            occ1_sim = self._calculate_set_similarity(
                profile1.get('applied_occupation_cd1s', set()),
                profile2.get('applied_occupation_cd1s', set())
            )
            similarity_scores.append(occ1_sim * self.FEATURE_WEIGHTS['occupation_cd1'])

            occ2_sim = self._calculate_set_similarity(
                profile1.get('applied_occupation_cd2s', set()),
                profile2.get('applied_occupation_cd2s', set())
            )
            similarity_scores.append(occ2_sim * self.FEATURE_WEIGHTS['occupation_cd2'])

            # 地域類似度
            pref_sim = self._calculate_set_similarity(
                profile1.get('applied_pref_cds', set()),
                profile2.get('applied_pref_cds', set())
            )
            similarity_scores.append(pref_sim * self.FEATURE_WEIGHTS['pref_cd'])

            # 雇用形態類似度
            emp_sim = self._calculate_set_similarity(
                profile1.get('applied_employment_type_cds', set()),
                profile2.get('applied_employment_type_cds', set())
            )
            similarity_scores.append(emp_sim * self.FEATURE_WEIGHTS['employment_type_cd'])

            # 給与レンジ類似度
            salary_sim = self._calculate_salary_similarity(
                profile1.get('applied_salary_stats', {}),
                profile2.get('applied_salary_stats', {})
            )
            similarity_scores.append(salary_sim * self.FEATURE_WEIGHTS['salary_range'])

            return sum(similarity_scores)

        except Exception as e:
            logger.error(f"プロファイル類似度計算エラー: {e}")
            return 0.0

    def _calculate_content_based_scores(
        self,
        user_id: UUID,
        job_ids: List[int]
    ) -> Dict[int, float]:
        """コンテンツベースフィルタリングスコア計算"""
        try:
            user_profile = self._get_user_profile_features(user_id)
            if not user_profile:
                return {job_id: 50.0 for job_id in job_ids}  # デフォルトスコア

            scores = {}
            for job_id in job_ids:
                job_features = self._get_job_features(job_id)
                if job_features:
                    score = self._calculate_job_profile_similarity(user_profile, job_features)
                    scores[job_id] = score * 100  # 0-100スケール
                else:
                    scores[job_id] = 50.0

            return scores

        except Exception as e:
            logger.error(f"コンテンツベーススコア計算エラー: {e}")
            return {job_id: 50.0 for job_id in job_ids}

    def _get_job_features(self, job_id: int) -> Optional[Dict]:
        """求人特徴量を取得"""
        if job_id in self.job_features_cache:
            return self.job_features_cache[job_id]

        try:
            query = text("""
                SELECT
                    j.occupation_cd1,
                    j.occupation_cd2,
                    j.pref_cd,
                    j.city_cd,
                    j.employment_type_cd,
                    j.min_salary,
                    j.max_salary,
                    j.feature_codes
                FROM jobs j
                WHERE j.job_id = :job_id
            """)

            result = self.db.execute(query, {"job_id": job_id})
            row = result.fetchone()

            if not row:
                return None

            features = {
                'occupation_cd1': row.occupation_cd1,
                'occupation_cd2': row.occupation_cd2,
                'pref_cd': row.pref_cd,
                'city_cd': row.city_cd,
                'employment_type_cd': row.employment_type_cd,
                'min_salary': row.min_salary,
                'max_salary': row.max_salary,
                'feature_codes': self._parse_comma_separated(row.feature_codes)
            }

            self.job_features_cache[job_id] = features
            return features

        except Exception as e:
            logger.error(f"求人特徴量取得エラー: {e}")
            return None

    def _calculate_job_profile_similarity(self, user_profile: Dict, job_features: Dict) -> float:
        """求人とユーザープロファイルの類似度計算"""
        similarity = 0.0

        # 職種マッチング
        if job_features.get('occupation_cd1') in user_profile.get('applied_occupation_cd1s', set()):
            similarity += self.FEATURE_WEIGHTS['occupation_cd1']

        if job_features.get('occupation_cd2') in user_profile.get('applied_occupation_cd2s', set()):
            similarity += self.FEATURE_WEIGHTS['occupation_cd2']

        # 地域マッチング
        if job_features.get('pref_cd') in user_profile.get('applied_pref_cds', set()):
            similarity += self.FEATURE_WEIGHTS['pref_cd']

        if job_features.get('city_cd') in user_profile.get('applied_city_cds', set()):
            similarity += self.FEATURE_WEIGHTS['city_cd']

        # 雇用形態マッチング
        if job_features.get('employment_type_cd') in user_profile.get('applied_employment_type_cds', set()):
            similarity += self.FEATURE_WEIGHTS['employment_type_cd']

        # 給与レンジマッチング
        job_avg_salary = (job_features.get('min_salary', 0) + job_features.get('max_salary', 0)) / 2
        user_salary_stats = user_profile.get('applied_salary_stats', {})
        if user_salary_stats and 'avg' in user_salary_stats:
            user_avg_salary = user_salary_stats['avg']
            salary_diff_ratio = abs(job_avg_salary - user_avg_salary) / max(user_avg_salary, 1)
            if salary_diff_ratio < 0.2:  # 20%以内
                similarity += self.FEATURE_WEIGHTS['salary_range']

        return similarity

    def _parse_comma_separated(self, value: str) -> set:
        """カンマ区切り文字列をセットに変換"""
        if not value:
            return set()
        return {item.strip() for item in str(value).split(',') if item.strip()}

    def _calculate_set_similarity(self, set1: set, set2: set) -> float:
        """集合の類似度計算（Jaccard係数）"""
        if not set1 or not set2:
            return 0.0
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        return intersection / union if union > 0 else 0.0

    def _calculate_salary_similarity(self, salary1: Dict, salary2: Dict) -> float:
        """給与統計の類似度計算"""
        if not salary1 or not salary2:
            return 0.0

        avg1 = salary1.get('avg', 0)
        avg2 = salary2.get('avg', 0)

        if avg1 == 0 or avg2 == 0:
            return 0.0

        # 平均給与の差から類似度計算
        diff_ratio = abs(avg1 - avg2) / max(avg1, avg2)
        return max(0.0, 1.0 - diff_ratio)

    def _predict_rating_for_job(
        self,
        user_id: UUID,
        job_id: int,
        similar_users: List[Tuple[UUID, float]]
    ) -> float:
        """類似ユーザーベースの評価予測"""
        # 簡素化した実装
        # 類似ユーザーの平均スコアに類似度を重み付け
        total_weighted_score = 0.0
        total_similarity = 0.0

        for similar_user_id, similarity in similar_users:
            # 類似ユーザーの該当求人への行動履歴を確認
            user_behavior = self._get_user_behavior(similar_user_id)
            job_interactions = [b for b in user_behavior if b['job_id'] == job_id]

            if job_interactions:
                # インタラクションスコア計算
                interaction_score = sum(
                    self.ACTION_WEIGHTS.get(interaction['action_type'], 1.0)
                    for interaction in job_interactions
                )
                total_weighted_score += interaction_score * similarity
                total_similarity += similarity

        if total_similarity > 0:
            predicted_score = total_weighted_score / total_similarity
            return min(100.0, predicted_score * 10)  # スケール調整
        else:
            return 0.0

    def _load_model_cache(self) -> bool:
        """モデルキャッシュを読み込み"""
        try:
            if os.path.exists(self.model_cache_path):
                with open(self.model_cache_path, 'rb') as f:
                    cache_data = pickle.load(f)
                    self.user_item_matrix = cache_data.get('user_item_matrix')
                    self.user_similarity_matrix = cache_data.get('user_similarity_matrix')
                    return True
        except Exception as e:
            logger.error(f"モデルキャッシュ読み込みエラー: {e}")
        return False

    def _save_model_cache(self, user_to_idx: Dict, job_to_idx: Dict):
        """モデルキャッシュを保存"""
        try:
            cache_data = {
                'user_item_matrix': self.user_item_matrix,
                'user_similarity_matrix': self.user_similarity_matrix,
                'user_to_idx': user_to_idx,
                'job_to_idx': job_to_idx,
                'timestamp': datetime.utcnow()
            }
            with open(self.model_cache_path, 'wb') as f:
                pickle.dump(cache_data, f)
        except Exception as e:
            logger.error(f"モデルキャッシュ保存エラー: {e}")

    def clear_cache(self):
        """キャッシュをクリア"""
        self.user_profiles_cache.clear()
        self.job_features_cache.clear()
        if os.path.exists(self.model_cache_path):
            os.remove(self.model_cache_path)
        logger.info("パーソナライズスコア計算キャッシュをクリア")