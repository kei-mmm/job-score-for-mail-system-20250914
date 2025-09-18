"""
ユーザープロファイル更新処理
ユーザーの応募履歴に基づくプロファイル情報の集計・更新
"""

import logging
import json
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from collections import defaultdict, Counter
import numpy as np

from app.models.user import Users, UserProfiles, UserActions
from ..checkpoint_manager import CheckpointManager

logger = logging.getLogger(__name__)

class ProfileUpdateProcessor:
    """ユーザープロファイル更新プロセッサー"""

    def __init__(self, db: Session, checkpoint_manager: CheckpointManager):
        self.db = db
        self.checkpoint = checkpoint_manager
        self.update_stats = {
            'total_users': 0,
            'updated_profiles': 0,
            'new_profiles': 0,
            'errors': 0
        }

    def execute_profile_update(self) -> bool:
        """プロファイル更新実行"""
        try:
            logger.info("ユーザープロファイル更新処理開始")

            # アクティブユーザー取得
            active_users = self._get_active_users()
            self.update_stats['total_users'] = len(active_users)

            if not active_users:
                logger.info("更新対象ユーザーがありません")
                return True

            logger.info(f"更新対象ユーザー: {len(active_users)}人")

            # バッチ処理
            batch_size = 100
            success = True

            for i in range(0, len(active_users), batch_size):
                batch_users = active_users[i:i + batch_size]
                batch_success = self._process_user_batch(batch_users)

                if not batch_success:
                    success = False
                    break

                # 進捗更新
                self.checkpoint.update_progress(
                    processed_users=len(batch_users)
                )

            self._log_update_statistics()
            return success

        except Exception as e:
            logger.error(f"プロファイル更新処理エラー: {e}")
            return False

    def _get_active_users(self) -> List[str]:
        """アクティブユーザー取得"""
        try:
            query = text("""
                SELECT DISTINCT u.user_id
                FROM users u
                INNER JOIN user_actions ua ON u.user_id = ua.user_id
                WHERE u.is_active = true
                    AND (
                        ua.action_date >= CURRENT_DATE - INTERVAL '30 days'
                        OR NOT EXISTS (
                            SELECT 1 FROM user_profiles up
                            WHERE up.user_id = u.user_id
                        )
                    )
            """)

            result = self.db.execute(query)
            user_ids = [str(row.user_id) for row in result]

            return user_ids

        except Exception as e:
            logger.error(f"アクティブユーザー取得エラー: {e}")
            return []

    def _process_user_batch(self, user_ids: List[str]) -> bool:
        """ユーザーバッチ処理"""
        try:
            for user_id in user_ids:
                try:
                    self._update_single_user_profile(user_id)
                    self.update_stats['updated_profiles'] += 1

                except Exception as e:
                    logger.error(f"個別ユーザープロファイル更新エラー ({user_id}): {e}")
                    self.update_stats['errors'] += 1

            self.db.commit()
            return True

        except Exception as e:
            logger.error(f"ユーザーバッチ処理エラー: {e}")
            self.db.rollback()
            return False

    def _update_single_user_profile(self, user_id: str):
        """単一ユーザーのプロファイル更新"""
        try:
            # ユーザー行動データ取得
            actions_data = self._get_user_actions_data(user_id)
            if not actions_data:
                return

            # 統計計算
            profile_data = self._calculate_profile_statistics(actions_data)

            # プロファイル更新または作成
            existing_profile = self.db.query(UserProfiles).filter(
                UserProfiles.user_id == user_id
            ).first()

            if existing_profile:
                self._update_existing_profile(existing_profile, profile_data)
            else:
                self._create_new_profile(user_id, profile_data)
                self.update_stats['new_profiles'] += 1

        except Exception as e:
            logger.error(f"単一ユーザープロファイル更新エラー: {e}")
            raise

    def _get_user_actions_data(self, user_id: str) -> List[Dict]:
        """ユーザー行動データ取得"""
        try:
            query = text("""
                SELECT
                    ua.action_type,
                    ua.action_date,
                    ua.job_id,
                    ua.pref_cd,
                    ua.city_cd,
                    ua.occupation_cd1,
                    ua.occupation_cd2,
                    ua.occupation_cd3,
                    ua.jobtype_detail,
                    ua.employment_type_cd,
                    ua.salary_type_cd,
                    ua.min_salary,
                    ua.max_salary,
                    ua.station_cd,
                    ua.feature_codes,
                    ua.endcl_cd,
                    ua.fee
                FROM user_actions ua
                WHERE ua.user_id = :user_id
                    AND ua.action_date >= CURRENT_DATE - INTERVAL '180 days'
                ORDER BY ua.action_date DESC
            """)

            result = self.db.execute(query, {"user_id": user_id})

            actions = []
            for row in result:
                actions.append({
                    'action_type': row.action_type,
                    'action_date': row.action_date,
                    'job_id': row.job_id,
                    'pref_cd': row.pref_cd,
                    'city_cd': row.city_cd,
                    'occupation_cd1': row.occupation_cd1,
                    'occupation_cd2': row.occupation_cd2,
                    'occupation_cd3': row.occupation_cd3,
                    'jobtype_detail': row.jobtype_detail,
                    'employment_type_cd': row.employment_type_cd,
                    'salary_type_cd': row.salary_type_cd,
                    'min_salary': row.min_salary,
                    'max_salary': row.max_salary,
                    'station_cd': row.station_cd,
                    'feature_codes': row.feature_codes,
                    'endcl_cd': row.endcl_cd,
                    'fee': row.fee
                })

            return actions

        except Exception as e:
            logger.error(f"ユーザー行動データ取得エラー: {e}")
            return []

    def _calculate_profile_statistics(self, actions_data: List[Dict]) -> Dict:
        """プロファイル統計計算"""
        try:
            # 応募アクションのみを対象
            applications = [action for action in actions_data if action['action_type'] == 'applied']

            if not applications:
                return self._get_empty_profile_data()

            # 各種集計
            pref_cds = [str(action['pref_cd']) for action in applications if action['pref_cd']]
            city_cds = [str(action['city_cd']) for action in applications if action['city_cd']]
            occupation_cd1s = [str(action['occupation_cd1']) for action in applications if action['occupation_cd1']]
            occupation_cd2s = [str(action['occupation_cd2']) for action in applications if action['occupation_cd2']]
            occupation_cd3s = [str(action['occupation_cd3']) for action in applications if action['occupation_cd3']]
            jobtype_details = [str(action['jobtype_detail']) for action in applications if action['jobtype_detail']]
            employment_type_cds = [str(action['employment_type_cd']) for action in applications if action['employment_type_cd']]
            salary_type_cds = [str(action['salary_type_cd']) for action in applications if action['salary_type_cd']]
            station_cds = [str(action['station_cd']) for action in applications if action['station_cd']]
            feature_codes_list = [action['feature_codes'] for action in applications if action['feature_codes']]
            endcl_cds = [str(action['endcl_cd']) for action in applications if action['endcl_cd']]

            # 給与統計
            salary_values = []
            for action in applications:
                if action['min_salary'] and action['max_salary']:
                    avg_salary = (action['min_salary'] + action['max_salary']) / 2
                    salary_values.append(avg_salary)

            salary_stats = {}
            if salary_values:
                salary_stats = {
                    'avg': np.mean(salary_values),
                    'median': np.median(salary_values),
                    'min': np.min(salary_values),
                    'max': np.max(salary_values),
                    'std': np.std(salary_values)
                }

            # スコアと手数料の統計
            fee_values = [action['fee'] for action in applications if action['fee']]
            avg_fee = np.mean(fee_values) if fee_values else 0

            # 特徴コードの展開
            all_feature_codes = []
            for feature_codes in feature_codes_list:
                if feature_codes:
                    codes = feature_codes.split(',')
                    all_feature_codes.extend([code.strip() for code in codes if code.strip()])

            # 日時情報
            action_dates = [action['action_date'] for action in applications]
            first_application_at = min(action_dates) if action_dates else None
            last_application_at = max(action_dates) if action_dates else None

            return {
                'applied_pref_cds': ','.join(self._get_top_items(pref_cds, 10)),
                'applied_city_cds': ','.join(self._get_top_items(city_cds, 20)),
                'applied_occupation_cd1s': ','.join(self._get_top_items(occupation_cd1s, 10)),
                'applied_occupation_cd2s': ','.join(self._get_top_items(occupation_cd2s, 15)),
                'applied_occupation_cd3s': ','.join(self._get_top_items(occupation_cd3s, 20)),
                'applied_jobtype_details': ','.join(self._get_top_items(jobtype_details, 20)),
                'applied_employment_type_cds': ','.join(self._get_top_items(employment_type_cds, 10)),
                'applied_salary_type_cds': ','.join(self._get_top_items(salary_type_cds, 10)),
                'applied_salary_stats': salary_stats,
                'applied_station_cds': ','.join(self._get_top_items(station_cds, 30)),
                'applied_feature_codes': ','.join(self._get_top_items(all_feature_codes, 30)),
                'applied_endcl_cds': ','.join(self._get_top_items(endcl_cds, 50)),
                'total_applications': len(applications),
                'avg_applied_score': 0,  # 後で計算
                'avg_applied_fee': avg_fee,
                'first_application_at': first_application_at,
                'last_application_at': last_application_at,
                'profile_updated_at': datetime.utcnow()
            }

        except Exception as e:
            logger.error(f"プロファイル統計計算エラー: {e}")
            return self._get_empty_profile_data()

    def _get_empty_profile_data(self) -> Dict:
        """空のプロファイルデータ"""
        return {
            'applied_pref_cds': '',
            'applied_city_cds': '',
            'applied_occupation_cd1s': '',
            'applied_occupation_cd2s': '',
            'applied_occupation_cd3s': '',
            'applied_jobtype_details': '',
            'applied_employment_type_cds': '',
            'applied_salary_type_cds': '',
            'applied_salary_stats': {},
            'applied_station_cds': '',
            'applied_feature_codes': '',
            'applied_endcl_cds': '',
            'total_applications': 0,
            'avg_applied_score': 0,
            'avg_applied_fee': 0,
            'first_application_at': None,
            'last_application_at': None,
            'profile_updated_at': datetime.utcnow()
        }

    def _get_top_items(self, items: List[str], limit: int) -> List[str]:
        """頻度順での上位アイテム取得"""
        if not items:
            return []

        counter = Counter(items)
        top_items = counter.most_common(limit)
        return [item for item, count in top_items]

    def _update_existing_profile(self, profile: UserProfiles, profile_data: Dict):
        """既存プロファイル更新"""
        try:
            for key, value in profile_data.items():
                if hasattr(profile, key):
                    setattr(profile, key, value)

        except Exception as e:
            logger.error(f"既存プロファイル更新エラー: {e}")
            raise

    def _create_new_profile(self, user_id: str, profile_data: Dict):
        """新規プロファイル作成"""
        try:
            profile_data['user_id'] = user_id
            profile_data['created_at'] = datetime.utcnow()

            profile = UserProfiles(**profile_data)
            self.db.add(profile)

        except Exception as e:
            logger.error(f"新規プロファイル作成エラー: {e}")
            raise

    def _log_update_statistics(self):
        """更新統計のログ出力"""
        stats = self.update_stats
        logger.info("=== プロファイル更新統計 ===")
        logger.info(f"対象ユーザー数: {stats['total_users']}")
        logger.info(f"更新プロファイル数: {stats['updated_profiles']}")
        logger.info(f"新規プロファイル数: {stats['new_profiles']}")
        logger.info(f"エラー数: {stats['errors']}")

    def get_update_statistics(self) -> Dict:
        """更新統計取得"""
        return self.update_stats.copy()