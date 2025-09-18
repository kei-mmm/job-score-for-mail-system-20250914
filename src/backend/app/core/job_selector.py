"""
40件求人選定アルゴリズム
6セクション構造での求人振り分けと重複除外処理
"""

import logging
from typing import Dict, List, Set, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)


class JobSelector:
    """
    40件の求人を6セクションに振り分けるクラス
    重複を除外し、各求人は1セクションのみに登場
    """

    def __init__(self, db: Session, user_id: str):
        self.db = db
        self.user_id = user_id
        self.selected_job_ids: Set[int] = set()
        self.user_profile = self._get_user_profile()
        self.user_location = self._get_user_location()
        self.recent_applications = self._get_recent_applications()

    def select_40_jobs(self) -> Dict[str, List[Dict]]:
        """
        40件を選定し、6セクションに振り分け
        優先順位: 編集部 → TOP5 → 地域別 → 近隣 → 高収入 → 新着
        """
        try:
            sections = {
                'editorial_picks': [],
                'top5': [],
                'regional': [],
                'nearby': [],
                'high_income': [],
                'new': []
            }

            # 0. 編集部おすすめの選定（最優先）
            sections['editorial_picks'] = self._select_editorial_picks(5)

            # 1. TOP5の選定（パーソナライズ）
            sections['top5'] = self._select_personalized_top5(5)

            # 2. 地域別求人の選定（都道府県内）
            sections['regional'] = self._select_regional_jobs(10)

            # 3. 近隣求人の選定（市区町村周辺）
            sections['nearby'] = self._select_nearby_jobs(8)

            # 4. 高収入・日払い求人の選定
            sections['high_income'] = self._select_high_income_jobs(7)

            # 5. 新着求人の選定
            sections['new'] = self._select_new_jobs(5)

            # 40件に満たない場合の補充
            self._fill_shortage(sections)

            # 統計ログ
            self._log_selection_statistics(sections)

            return sections

        except Exception as e:
            logger.error(f"40件求人選定エラー: {e}")
            return {}

    def _select_editorial_picks(self, count: int) -> List[Dict]:
        """編集部おすすめ：fee×応募クリック数の上位"""
        try:
            # 最近応募した企業を除外
            excluded_companies = [app['endcl_cd'] for app in self.recent_applications]
            excluded_clause = ""
            if excluded_companies:
                excluded_clause = f"AND j.endcl_cd NOT IN ({','.join(map(str, excluded_companies))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd, j.fee,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       COALESCE(stats.click_count, 0) as click_count,
                       (j.fee * COALESCE(stats.click_count, 1)) as editorial_score,
                       jf.feature_codes
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                LEFT JOIN (
                    SELECT job_id, COUNT(*) as click_count
                    FROM user_actions
                    WHERE action_type = 'click'
                    AND created_at >= NOW() - INTERVAL '30 days'
                    GROUP BY job_id
                ) stats ON j.job_id = stats.job_id
                LEFT JOIN (
                    SELECT job_id, STRING_AGG(feature_cd::text, ',') as feature_codes
                    FROM job_features
                    GROUP BY job_id
                ) jf ON j.job_id = jf.job_id
                WHERE j.is_active = true
                AND j.fee > 500
                AND j.employment_type_cd IN (1, 3, 6, 8)
                {excluded_clause}
                ORDER BY editorial_score DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {'count': count * 3}).fetchall()

            selected = []
            for row in result:
                if len(selected) >= count:
                    break

                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': f"人気度: {row.click_count}クリック",
                    'section_type': 'editorial_picks'
                }

                # 地域重み付けを適用
                location_weight = self._get_location_weight(row.pref_name, row.city_name)
                job_data['weighted_score'] = row.editorial_score * location_weight

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            # 地域重み付けでソート
            selected.sort(key=lambda x: x['weighted_score'], reverse=True)

            logger.info(f"編集部おすすめ選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"編集部おすすめ選定エラー: {e}")
            return []

    def _select_personalized_top5(self, count: int) -> List[Dict]:
        """パーソナライズドTOP5：ユーザー属性に基づく推薦"""
        try:
            # ユーザーの職種履歴から推薦職種を特定
            preferred_occupations = self._get_preferred_occupations()

            # 最近応募した企業を除外
            excluded_companies = [app['endcl_cd'] for app in self.recent_applications]
            excluded_clause = ""
            if excluded_companies:
                excluded_clause = f"AND j.endcl_cd NOT IN ({','.join(map(str, excluded_companies))})"

            # 既に選択された求人も除外
            excluded_jobs_clause = ""
            if self.selected_job_ids:
                excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       j.occupation_large_cd, j.occupation_middle_cd,
                       ((j.min_salary + j.max_salary) / 2 * 0.4 + j.fee * 0.3) as basic_score
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                WHERE j.is_active = true
                AND j.fee > 500
                AND j.employment_type_cd IN (1, 3, 6, 8)
                {excluded_clause}
                {excluded_jobs_clause}
                ORDER BY basic_score DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {'count': count * 2}).fetchall()

            selected = []
            for row in result:
                if len(selected) >= count:
                    break

                # 職種マッチング加点
                occupation_boost = 1.0
                if row.occupation_large_cd in preferred_occupations:
                    occupation_boost = 1.5
                elif row.occupation_middle_cd in preferred_occupations:
                    occupation_boost = 1.3

                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': "あなたにマッチ",
                    'section_type': 'top5'
                }

                # 地域重み付けと職種重み付けを適用
                location_weight = self._get_location_weight(row.pref_name, row.city_name)
                job_data['weighted_score'] = row.basic_score * location_weight * occupation_boost

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            # 重み付きスコアでソート
            selected.sort(key=lambda x: x['weighted_score'], reverse=True)

            logger.info(f"パーソナライズTOP5選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"パーソナライズTOP5選定エラー: {e}")
            return []

    def _select_regional_jobs(self, count: int) -> List[Dict]:
        """地域別求人: ユーザーの推定都道府県から（職種マッチング重視）"""
        try:
            user_prefecture = self.user_location.get('pref_cd', 13)  # デフォルト東京都

            # 既に選択された求人を除外
            excluded_jobs_clause = ""
            if self.selected_job_ids:
                excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       j.created_at, j.fee
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                WHERE j.is_active = true
                AND j.fee > 500
                AND j.employment_type_cd IN (1, 3, 6, 8)
                AND j.pref_cd = :pref_cd
                {excluded_jobs_clause}
                ORDER BY j.created_at DESC, j.fee DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {
                'pref_cd': user_prefecture,
                'count': count
            }).fetchall()

            selected = []
            for row in result:
                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': "地域おすすめ",
                    'section_type': 'regional'
                }

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            logger.info(f"地域別求人選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"地域別求人選定エラー: {e}")
            return []

    def _select_nearby_jobs(self, count: int) -> List[Dict]:
        """近隣求人: ユーザーの推定市区町村とその隣接エリア"""
        try:
            user_city = self.user_location.get('city_cd', 13101)  # デフォルト千代田区
            nearby_cities = self._get_nearby_cities(user_city)

            # 既に選択された求人を除外
            excluded_jobs_clause = ""
            if self.selected_job_ids:
                excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       j.updated_at
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                WHERE j.is_active = true
                AND j.fee > 500
                AND j.employment_type_cd IN (1, 3, 6, 8)
                AND j.city_cd = ANY(:city_cds)
                {excluded_jobs_clause}
                ORDER BY j.updated_at DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {
                'city_cds': nearby_cities,
                'count': count
            }).fetchall()

            selected = []
            for row in result:
                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': "近場で通勤便利",
                    'section_type': 'nearby'
                }

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            logger.info(f"近隣求人選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"近隣求人選定エラー: {e}")
            return []

    def _select_high_income_jobs(self, count: int) -> List[Dict]:
        """高収入・日払いバイト：高時給または日払い可能な求人"""
        try:
            # 既に選択された求人を除外
            excluded_jobs_clause = ""
            if self.selected_job_ids:
                excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       j.fee, jf.feature_codes
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                LEFT JOIN (
                    SELECT job_id, STRING_AGG(feature_cd::text, ',') as feature_codes
                    FROM job_features
                    GROUP BY job_id
                ) jf ON j.job_id = jf.job_id
                WHERE j.is_active = true
                AND j.fee > 1000  -- 高収入基準
                AND j.min_salary >= 1500  -- 時給1500円以上
                AND j.employment_type_cd IN (1, 3, 6, 8)
                {excluded_jobs_clause}
                ORDER BY (j.min_salary + j.max_salary) DESC, j.fee DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {'count': count}).fetchall()

            selected = []
            for row in result:
                # 日払い特典判定
                is_daily_payment = False
                if row.feature_codes and '212' in str(row.feature_codes):
                    is_daily_payment = True

                features = f"高収入・応募報酬{row.fee}円"
                if is_daily_payment:
                    features += "・日払いOK"

                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': features,
                    'section_type': 'high_income'
                }

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            logger.info(f"高収入求人選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"高収入求人選定エラー: {e}")
            return []

    def _select_new_jobs(self, count: int) -> List[Dict]:
        """新着求人の選定"""
        try:
            # 既に選択された求人を除外
            excluded_jobs_clause = ""
            if self.selected_job_ids:
                excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

            query = text(f"""
                SELECT j.job_id, j.application_name, j.endcl_cd,
                       c.name as company_name, j.min_salary, j.max_salary,
                       p.name as pref_name, ct.name as city_name,
                       j.created_at
                FROM jobs j
                LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                WHERE j.is_active = true
                AND j.fee > 500
                AND j.employment_type_cd IN (1, 3, 6, 8)
                AND j.created_at >= NOW() - INTERVAL '7 days'  -- 1週間以内
                {excluded_jobs_clause}
                ORDER BY j.created_at DESC
                LIMIT :count
            """)

            result = self.db.execute(query, {'count': count}).fetchall()

            selected = []
            for row in result:
                job_data = {
                    'job_id': row.job_id,
                    'application_name': row.application_name,
                    'company_name': row.company_name,
                    'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                    'location': f"{row.pref_name}{row.city_name}",
                    'features': "新着求人",
                    'section_type': 'new'
                }

                selected.append(job_data)
                self.selected_job_ids.add(row.job_id)

            logger.info(f"新着求人選定完了: {len(selected)}件")
            return selected

        except Exception as e:
            logger.error(f"新着求人選定エラー: {e}")
            return []

    def _fill_shortage(self, sections: Dict[str, List[Dict]]):
        """40件に満たない場合の補充"""
        try:
            total_count = sum(len(jobs) for jobs in sections.values())

            if total_count < 40:
                shortage = 40 - total_count
                logger.info(f"求人不足を補充: {shortage}件")

                # 既に選択された求人を除外
                excluded_jobs_clause = ""
                if self.selected_job_ids:
                    excluded_jobs_clause = f"AND j.job_id NOT IN ({','.join(map(str, self.selected_job_ids))})"

                query = text(f"""
                    SELECT j.job_id, j.application_name, j.endcl_cd,
                           c.name as company_name, j.min_salary, j.max_salary,
                           p.name as pref_name, ct.name as city_name,
                           ((j.min_salary + j.max_salary) / 2 * 0.4 + j.fee * 0.3) as score
                    FROM jobs j
                    LEFT JOIN companies c ON j.endcl_cd = c.endcl_cd
                    LEFT JOIN prefectures p ON j.pref_cd = p.pref_cd
                    LEFT JOIN cities ct ON j.city_cd = ct.city_cd
                    WHERE j.is_active = true
                    AND j.fee > 500
                    AND j.employment_type_cd IN (1, 3, 6, 8)
                    {excluded_jobs_clause}
                    ORDER BY score DESC
                    LIMIT :count
                """)

                result = self.db.execute(query, {'count': shortage}).fetchall()

                # 各セクションに均等に配分
                section_names = ['regional', 'nearby', 'high_income', 'new']
                for i, row in enumerate(result):
                    if i < shortage:
                        target_section = section_names[i % len(section_names)]

                        job_data = {
                            'job_id': row.job_id,
                            'application_name': row.application_name,
                            'company_name': row.company_name,
                            'salary': f"時給{row.min_salary}-{row.max_salary}円" if row.min_salary else "応相談",
                            'location': f"{row.pref_name}{row.city_name}",
                            'features': "補充求人",
                            'section_type': target_section
                        }

                        sections[target_section].append(job_data)
                        self.selected_job_ids.add(row.job_id)

        except Exception as e:
            logger.error(f"求人補充エラー: {e}")

    def _get_user_profile(self) -> Dict:
        """ユーザープロフィール取得"""
        try:
            query = text("""
                SELECT age_cd, gender_cd, pref_cd, city_cd,
                       occupation_large_cd, occupation_middle_cd
                FROM user_profiles
                WHERE user_id = :user_id
                LIMIT 1
            """)

            result = self.db.execute(query, {'user_id': self.user_id}).fetchone()

            if result:
                return {
                    'age_cd': result.age_cd,
                    'gender_cd': result.gender_cd,
                    'pref_cd': result.pref_cd,
                    'city_cd': result.city_cd,
                    'occupation_large_cd': result.occupation_large_cd,
                    'occupation_middle_cd': result.occupation_middle_cd
                }
            else:
                return {
                    'age_cd': 3,  # デフォルト
                    'gender_cd': 1,
                    'pref_cd': 13,  # 東京都
                    'city_cd': 13101,  # 千代田区
                    'occupation_large_cd': 1,
                    'occupation_middle_cd': 101
                }

        except Exception as e:
            logger.error(f"ユーザープロフィール取得エラー: {e}")
            return {}

    def _get_user_location(self) -> Dict:
        """ユーザーの地域情報を取得"""
        profile = self.user_profile
        return {
            'pref_cd': profile.get('pref_cd', 13),
            'city_cd': profile.get('city_cd', 13101)
        }

    def _get_recent_applications(self) -> List[Dict]:
        """過去2週間の応募履歴を取得"""
        try:
            query = text("""
                SELECT DISTINCT j.endcl_cd, j.city_cd, j.occupation_large_cd, j.occupation_middle_cd
                FROM user_actions ua
                JOIN jobs j ON ua.job_id = j.job_id
                WHERE ua.user_id = :user_id
                AND ua.action_type = 'apply'
                AND ua.created_at >= NOW() - INTERVAL '14 days'
                ORDER BY ua.created_at DESC
            """)

            result = self.db.execute(query, {'user_id': self.user_id}).fetchall()

            return [
                {
                    'endcl_cd': row.endcl_cd,
                    'city_cd': row.city_cd,
                    'occupation_large_cd': row.occupation_large_cd,
                    'occupation_middle_cd': row.occupation_middle_cd
                }
                for row in result
            ]

        except Exception as e:
            logger.error(f"最近の応募履歴取得エラー: {e}")
            return []

    def _get_preferred_occupations(self) -> List[int]:
        """ユーザーの好み職種を取得"""
        profile = self.user_profile
        applications = self.recent_applications

        preferred = set()

        # プロフィールから
        if profile.get('occupation_large_cd'):
            preferred.add(profile['occupation_large_cd'])
        if profile.get('occupation_middle_cd'):
            preferred.add(profile['occupation_middle_cd'])

        # 応募履歴から
        for app in applications:
            if app.get('occupation_large_cd'):
                preferred.add(app['occupation_large_cd'])
            if app.get('occupation_middle_cd'):
                preferred.add(app['occupation_middle_cd'])

        return list(preferred)

    def _get_nearby_cities(self, city_cd: int) -> List[int]:
        """隣接市区町村のリストを取得（簡易版）"""
        try:
            # 簡易実装：同じ都道府県の市区町村を返す
            prefecture_cd = city_cd // 1000
            nearby = [city_cd]  # 自身を含む

            query = text("""
                SELECT city_cd FROM cities
                WHERE pref_cd = :pref_cd
                AND city_cd != :city_cd
                ORDER BY city_cd
                LIMIT 5
            """)

            result = self.db.execute(query, {
                'pref_cd': prefecture_cd,
                'city_cd': city_cd
            }).fetchall()

            for row in result:
                nearby.append(row.city_cd)

            return nearby

        except Exception as e:
            logger.error(f"隣接市区町村取得エラー: {e}")
            return [city_cd]

    def _get_location_weight(self, pref_name: str, city_name: str) -> float:
        """地域重み付け計算"""
        try:
            user_pref_cd = self.user_location.get('pref_cd', 13)
            user_city_cd = self.user_location.get('city_cd', 13101)

            # 市区町村が一致
            if city_name and str(user_city_cd) in str(city_name):
                return 1.0

            # 都道府県が一致
            if pref_name and str(user_pref_cd) in str(pref_name):
                return 0.8

            # その他
            return 0.5

        except Exception as e:
            logger.error(f"地域重み付け計算エラー: {e}")
            return 0.5

    def _log_selection_statistics(self, sections: Dict[str, List[Dict]]):
        """選定統計のログ出力"""
        total_count = sum(len(jobs) for jobs in sections.values())

        logger.info("=== 40件求人選定統計 ===")
        for section_key, jobs in sections.items():
            logger.info(f"{section_key}: {len(jobs)}件")

        logger.info(f"総選定数: {total_count}件")
        logger.info(f"重複除外済み求人ID数: {len(self.selected_job_ids)}件")

    def get_selection_summary(self) -> Dict:
        """選定サマリー取得"""
        return {
            'total_selected': len(self.selected_job_ids),
            'selected_job_ids': list(self.selected_job_ids),
            'user_location': self.user_location,
            'preferred_occupations': self._get_preferred_occupations()
        }