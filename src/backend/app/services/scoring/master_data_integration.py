"""
マスターデータ統合処理
スコアリングで使用するマスターデータの統合管理
"""

import logging
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timedelta
import json
import pickle
import os
from collections import defaultdict

logger = logging.getLogger(__name__)

class MasterDataIntegrator:
    """マスターデータ統合クラス"""

    def __init__(self, db: Session):
        self.db = db
        self.cache = {}
        self.cache_timestamps = {}
        self.cache_duration = timedelta(hours=6)  # 6時間キャッシュ

    def get_prefecture_master(self) -> Dict[int, Dict]:
        """都道府県マスターデータ取得"""
        cache_key = 'prefecture_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    pref_cd,
                    pref_name,
                    region_name,
                    is_major_city,
                    population_rank
                FROM prefecture_master
                WHERE is_active = true
                ORDER BY pref_cd
            """)

            result = self.db.execute(query)

            prefecture_data = {}
            for row in result:
                prefecture_data[row.pref_cd] = {
                    'pref_name': row.pref_name,
                    'region_name': row.region_name,
                    'is_major_city': row.is_major_city or False,
                    'population_rank': row.population_rank or 999
                }

            self._update_cache(cache_key, prefecture_data)
            logger.info(f"都道府県マスターデータ取得完了: {len(prefecture_data)}件")
            return prefecture_data

        except Exception as e:
            logger.error(f"都道府県マスターデータ取得エラー: {e}")
            return {}

    def get_city_master(self) -> Dict[int, Dict]:
        """市区町村マスターデータ取得"""
        cache_key = 'city_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    city_cd,
                    pref_cd,
                    city_name,
                    city_kana,
                    is_major_city,
                    population,
                    adjacent_city_cds
                FROM city_master
                WHERE is_active = true
                ORDER BY pref_cd, city_cd
            """)

            result = self.db.execute(query)

            city_data = {}
            for row in result:
                adjacent_cities = []
                if row.adjacent_city_cds:
                    try:
                        adjacent_cities = [
                            int(cd.strip()) for cd in str(row.adjacent_city_cds).split(',')
                            if cd.strip().isdigit()
                        ]
                    except:
                        adjacent_cities = []

                city_data[row.city_cd] = {
                    'pref_cd': row.pref_cd,
                    'city_name': row.city_name,
                    'city_kana': row.city_kana,
                    'is_major_city': row.is_major_city or False,
                    'population': row.population or 0,
                    'adjacent_cities': adjacent_cities
                }

            self._update_cache(cache_key, city_data)
            logger.info(f"市区町村マスターデータ取得完了: {len(city_data)}件")
            return city_data

        except Exception as e:
            logger.error(f"市区町村マスターデータ取得エラー: {e}")
            return {}

    def get_occupation_master(self) -> Dict[str, Dict]:
        """職種マスターデータ取得"""
        cache_key = 'occupation_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    occupation_cd1,
                    occupation_cd2,
                    occupation_cd3,
                    occupation_name1,
                    occupation_name2,
                    occupation_name3,
                    job_type_detail,
                    is_popular,
                    avg_salary_range
                FROM occupation_master
                WHERE is_active = true
                ORDER BY occupation_cd1, occupation_cd2, occupation_cd3
            """)

            result = self.db.execute(query)

            occupation_data = {}
            for row in result:
                # 階層キーを作成
                key1 = f"{row.occupation_cd1}"
                key2 = f"{row.occupation_cd1}-{row.occupation_cd2}" if row.occupation_cd2 else None
                key3 = f"{row.occupation_cd1}-{row.occupation_cd2}-{row.occupation_cd3}" if row.occupation_cd3 else None

                # レベル1（大分類）
                if key1 not in occupation_data:
                    occupation_data[key1] = {
                        'level': 1,
                        'occupation_cd1': row.occupation_cd1,
                        'occupation_name1': row.occupation_name1,
                        'children': {}
                    }

                # レベル2（中分類）
                if key2 and row.occupation_cd2:
                    if key2 not in occupation_data:
                        occupation_data[key2] = {
                            'level': 2,
                            'occupation_cd1': row.occupation_cd1,
                            'occupation_cd2': row.occupation_cd2,
                            'occupation_name1': row.occupation_name1,
                            'occupation_name2': row.occupation_name2,
                            'children': {}
                        }

                # レベル3（小分類）
                if key3 and row.occupation_cd3:
                    occupation_data[key3] = {
                        'level': 3,
                        'occupation_cd1': row.occupation_cd1,
                        'occupation_cd2': row.occupation_cd2,
                        'occupation_cd3': row.occupation_cd3,
                        'occupation_name1': row.occupation_name1,
                        'occupation_name2': row.occupation_name2,
                        'occupation_name3': row.occupation_name3,
                        'job_type_detail': row.job_type_detail,
                        'is_popular': row.is_popular or False,
                        'avg_salary_range': row.avg_salary_range
                    }

            self._update_cache(cache_key, occupation_data)
            logger.info(f"職種マスターデータ取得完了: {len(occupation_data)}件")
            return occupation_data

        except Exception as e:
            logger.error(f"職種マスターデータ取得エラー: {e}")
            return {}

    def get_employment_type_master(self) -> Dict[int, Dict]:
        """雇用形態マスターデータ取得"""
        cache_key = 'employment_type_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    employment_type_cd,
                    employment_type_name,
                    is_part_time,
                    is_full_time,
                    typical_salary_type,
                    description
                FROM employment_type_master
                WHERE is_active = true
                ORDER BY employment_type_cd
            """)

            result = self.db.execute(query)

            employment_data = {}
            for row in result:
                employment_data[row.employment_type_cd] = {
                    'employment_type_name': row.employment_type_name,
                    'is_part_time': row.is_part_time or False,
                    'is_full_time': row.is_full_time or False,
                    'typical_salary_type': row.typical_salary_type,
                    'description': row.description
                }

            self._update_cache(cache_key, employment_data)
            logger.info(f"雇用形態マスターデータ取得完了: {len(employment_data)}件")
            return employment_data

        except Exception as e:
            logger.error(f"雇用形態マスターデータ取得エラー: {e}")
            return {}

    def get_salary_type_master(self) -> Dict[int, Dict]:
        """給与タイプマスターデータ取得"""
        cache_key = 'salary_type_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    salary_type_cd,
                    salary_type_name,
                    unit_name,
                    hourly_conversion_rate,
                    display_order
                FROM salary_type_master
                WHERE is_active = true
                ORDER BY display_order
            """)

            result = self.db.execute(query)

            salary_type_data = {}
            for row in result:
                salary_type_data[row.salary_type_cd] = {
                    'salary_type_name': row.salary_type_name,
                    'unit_name': row.unit_name,
                    'hourly_conversion_rate': float(row.hourly_conversion_rate or 1.0),
                    'display_order': row.display_order or 999
                }

            self._update_cache(cache_key, salary_type_data)
            logger.info(f"給与タイプマスターデータ取得完了: {len(salary_type_data)}件")
            return salary_type_data

        except Exception as e:
            logger.error(f"給与タイプマスターデータ取得エラー: {e}")
            return {}

    def get_feature_codes_master(self) -> Dict[str, Dict]:
        """特徴コードマスターデータ取得"""
        cache_key = 'feature_codes_master'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            query = text("""
                SELECT
                    feature_code,
                    feature_name,
                    category,
                    description,
                    icon_class,
                    display_priority,
                    is_highlight
                FROM feature_codes_master
                WHERE is_active = true
                ORDER BY category, display_priority
            """)

            result = self.db.execute(query)

            feature_data = {}
            for row in result:
                feature_data[row.feature_code] = {
                    'feature_name': row.feature_name,
                    'category': row.category,
                    'description': row.description,
                    'icon_class': row.icon_class,
                    'display_priority': row.display_priority or 999,
                    'is_highlight': row.is_highlight or False
                }

            self._update_cache(cache_key, feature_data)
            logger.info(f"特徴コードマスターデータ取得完了: {len(feature_data)}件")
            return feature_data

        except Exception as e:
            logger.error(f"特徴コードマスターデータ取得エラー: {e}")
            return {}

    def get_needs_categories(self) -> Dict[str, Dict]:
        """ニーズカテゴリマスターデータ取得"""
        cache_key = 'needs_categories'

        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]

        try:
            # ニーズカテゴリの判定ルールも含めて取得
            categories = {
                'daily_payment': {
                    'name': '日払い・週払い',
                    'keywords': ['日払い', '即日払い', '週払い', 'daily', 'weekly'],
                    'priority': 1,
                    'description': '日払いや週払い対応の求人'
                },
                'high_salary': {
                    'name': '高時給',
                    'keywords': ['高時給', '時給1500円以上', '時給1800円以上'],
                    'priority': 2,
                    'description': 'エリア平均より20%以上高い時給の求人',
                    'salary_multiplier': 1.2
                },
                'short_term': {
                    'name': '短期・単発',
                    'keywords': ['短期', '単発', '1日のみ', 'イベント', '短時間'],
                    'priority': 3,
                    'description': '短期間や単発の求人'
                },
                'inexperienced_welcome': {
                    'name': '未経験歓迎',
                    'keywords': ['未経験', '初心者', '研修あり', 'はじめて'],
                    'priority': 4,
                    'description': '未経験者歓迎の求人'
                },
                'student_welcome': {
                    'name': '学生歓迎',
                    'keywords': ['学生', '大学生', '専門学生', '高校生', 'フリーター'],
                    'priority': 5,
                    'description': '学生やフリーター歓迎の求人'
                },
                'flexible_schedule': {
                    'name': 'シフト自由',
                    'keywords': ['シフト自由', '時間選択可', 'フレックス', '自由シフト'],
                    'priority': 6,
                    'description': 'シフトや勤務時間が自由な求人'
                },
                'remote_work': {
                    'name': 'リモートワーク',
                    'keywords': ['在宅', 'リモート', 'テレワーク', '自宅', 'オンライン'],
                    'priority': 7,
                    'description': '在宅・リモートワーク可能な求人'
                },
                'no_experience': {
                    'name': '資格不要',
                    'keywords': ['資格不要', '資格なし', '特別なスキル不要'],
                    'priority': 8,
                    'description': '特別な資格やスキルが不要な求人'
                },
                'transportation_provided': {
                    'name': '交通費支給',
                    'keywords': ['交通費支給', '交通費全額', '通勤手当'],
                    'priority': 9,
                    'description': '交通費支給がある求人'
                },
                'meal_provided': {
                    'name': '食事付き',
                    'keywords': ['食事付き', '食事支給', '昼食付', '賄い'],
                    'priority': 10,
                    'description': '食事付きの求人'
                },
                'uniform_provided': {
                    'name': '制服貸与',
                    'keywords': ['制服貸与', '作業服', '制服あり'],
                    'priority': 11,
                    'description': '制服や作業服貸与の求人'
                },
                'social_insurance': {
                    'name': '社会保険完備',
                    'keywords': ['社会保険', '雇用保険', '労災保険', '健康保険'],
                    'priority': 12,
                    'description': '社会保険完備の求人'
                },
                'bonus_available': {
                    'name': 'ボーナス・昇給',
                    'keywords': ['ボーナス', '昇給', '賞与', 'インセンティブ'],
                    'priority': 13,
                    'description': 'ボーナスや昇給制度のある求人'
                },
                'night_shift': {
                    'name': '夜勤・深夜',
                    'keywords': ['夜勤', '深夜', '22時以降', '夜間', '24時間'],
                    'priority': 14,
                    'description': '夜勤や深夜勤務の求人'
                }
            }

            self._update_cache(cache_key, categories)
            logger.info(f"ニーズカテゴリ取得完了: {len(categories)}件")
            return categories

        except Exception as e:
            logger.error(f"ニーズカテゴリ取得エラー: {e}")
            return {}

    def get_comprehensive_master_data(self) -> Dict[str, Any]:
        """全マスターデータの包括取得"""
        try:
            logger.info("包括マスターデータ取得開始")

            comprehensive_data = {
                'prefectures': self.get_prefecture_master(),
                'cities': self.get_city_master(),
                'occupations': self.get_occupation_master(),
                'employment_types': self.get_employment_type_master(),
                'salary_types': self.get_salary_type_master(),
                'feature_codes': self.get_feature_codes_master(),
                'needs_categories': self.get_needs_categories(),
                'metadata': {
                    'updated_at': datetime.utcnow().isoformat(),
                    'total_records': {
                        'prefectures': len(self.get_prefecture_master()),
                        'cities': len(self.get_city_master()),
                        'occupations': len(self.get_occupation_master()),
                        'employment_types': len(self.get_employment_type_master()),
                        'salary_types': len(self.get_salary_type_master()),
                        'feature_codes': len(self.get_feature_codes_master()),
                        'needs_categories': len(self.get_needs_categories())
                    }
                }
            }

            logger.info("包括マスターデータ取得完了")
            return comprehensive_data

        except Exception as e:
            logger.error(f"包括マスターデータ取得エラー: {e}")
            return {}

    def categorize_job_by_needs(self, job_data: Dict) -> List[str]:
        """求人をニーズカテゴリで分類"""
        try:
            needs_categories = self.get_needs_categories()
            matched_categories = []

            # 検索対象テキスト準備
            search_texts = [
                job_data.get('application_name', ''),
                job_data.get('job_contents', ''),
                job_data.get('job_contents_detail', ''),
                job_data.get('welfare', ''),
                job_data.get('salary', ''),
                job_data.get('requirement', '')
            ]
            combined_text = ' '.join([text for text in search_texts if text]).lower()

            # キーワードマッチング
            for category_code, category_info in needs_categories.items():
                keywords = category_info.get('keywords', [])

                for keyword in keywords:
                    if keyword.lower() in combined_text:
                        matched_categories.append(category_code)
                        break

            # 高時給の特別判定
            if 'high_salary' not in matched_categories:
                avg_salary = (job_data.get('min_salary', 0) + job_data.get('max_salary', 0)) / 2
                if avg_salary > 0:
                    # エリア平均との比較が必要（簡素化した判定）
                    if avg_salary >= 1500:  # 基準値での判定
                        matched_categories.append('high_salary')

            # 未経験フラグの確認
            if job_data.get('inexperience_flg') and 'inexperienced_welcome' not in matched_categories:
                matched_categories.append('inexperienced_welcome')

            return matched_categories

        except Exception as e:
            logger.error(f"ニーズカテゴリ分類エラー: {e}")
            return []

    def get_location_hierarchy(self, pref_cd: int, city_cd: int) -> Dict:
        """地域階層情報取得"""
        try:
            prefectures = self.get_prefecture_master()
            cities = self.get_city_master()

            hierarchy = {
                'prefecture': prefectures.get(pref_cd, {}),
                'city': cities.get(city_cd, {}),
                'adjacent_cities': []
            }

            # 隣接都市情報追加
            city_info = cities.get(city_cd, {})
            if city_info and 'adjacent_cities' in city_info:
                adjacent_info = []
                for adj_city_cd in city_info['adjacent_cities']:
                    adj_info = cities.get(adj_city_cd, {})
                    if adj_info:
                        adjacent_info.append({
                            'city_cd': adj_city_cd,
                            'city_name': adj_info.get('city_name'),
                            'pref_cd': adj_info.get('pref_cd')
                        })
                hierarchy['adjacent_cities'] = adjacent_info

            return hierarchy

        except Exception as e:
            logger.error(f"地域階層情報取得エラー: {e}")
            return {}

    def _is_cache_valid(self, cache_key: str) -> bool:
        """キャッシュ有効性チェック"""
        if cache_key not in self.cache:
            return False

        if cache_key not in self.cache_timestamps:
            return False

        cached_time = self.cache_timestamps[cache_key]
        return datetime.utcnow() - cached_time < self.cache_duration

    def _update_cache(self, cache_key: str, data: Any):
        """キャッシュ更新"""
        self.cache[cache_key] = data
        self.cache_timestamps[cache_key] = datetime.utcnow()

    def clear_cache(self, cache_key: Optional[str] = None):
        """キャッシュクリア"""
        if cache_key:
            self.cache.pop(cache_key, None)
            self.cache_timestamps.pop(cache_key, None)
            logger.info(f"キャッシュクリア: {cache_key}")
        else:
            self.cache.clear()
            self.cache_timestamps.clear()
            logger.info("全キャッシュクリア")

    def refresh_all_cache(self):
        """全キャッシュ強制更新"""
        logger.info("全マスターデータキャッシュ強制更新開始")

        self.clear_cache()

        # 全データを再取得
        self.get_prefecture_master()
        self.get_city_master()
        self.get_occupation_master()
        self.get_employment_type_master()
        self.get_salary_type_master()
        self.get_feature_codes_master()
        self.get_needs_categories()

        logger.info("全マスターデータキャッシュ強制更新完了")