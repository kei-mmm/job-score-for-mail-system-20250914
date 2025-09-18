"""
求人データ取込処理
外部APIやCSVファイルからの求人データインポート
"""

import logging
import pandas as pd
import requests
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text, and_, or_
import csv
import io
import os
from pathlib import Path
import hashlib
import json

from app.models.job import Jobs, JobsMatchRaw, JobsContentsRaw
from app.models.base import Base
from ..checkpoint_manager import CheckpointManager

logger = logging.getLogger(__name__)

class JobImportProcessor:
    """求人データ取込プロセッサー"""

    def __init__(self, db: Session, checkpoint_manager: CheckpointManager):
        self.db = db
        self.checkpoint = checkpoint_manager
        self.import_stats = {
            'total_processed': 0,
            'new_jobs': 0,
            'updated_jobs': 0,
            'skipped_jobs': 0,
            'error_jobs': 0,
            'sources': {}
        }

    def execute_import(self) -> bool:
        """求人データ取込実行"""
        try:
            logger.info("求人データ取込処理開始")

            # データソース設定取得
            data_sources = self._get_data_source_config()

            success = True
            for source_name, source_config in data_sources.items():
                try:
                    logger.info(f"データソース処理開始: {source_name}")

                    source_success = self._process_data_source(source_name, source_config)
                    if not source_success:
                        success = False
                        logger.error(f"データソース処理失敗: {source_name}")
                    else:
                        logger.info(f"データソース処理完了: {source_name}")

                    # 進捗更新
                    self.checkpoint.update_progress(
                        custom_metrics={'source_completed': source_name}
                    )

                except Exception as e:
                    logger.error(f"データソース処理エラー ({source_name}): {e}")
                    self.import_stats['sources'][source_name] = {'status': 'error', 'error': str(e)}
                    success = False

            # 派生テーブル更新
            if success:
                self._update_derived_tables()

            # 統計出力
            self._log_import_statistics()

            return success

        except Exception as e:
            logger.error(f"求人データ取込処理エラー: {e}")
            return False

    def _get_data_source_config(self) -> Dict[str, Dict]:
        """データソース設定取得"""
        return {
            'api_source_1': {
                'type': 'api',
                'url': os.getenv('JOB_API_URL_1', 'https://api.example.com/jobs'),
                'headers': {
                    'Authorization': f"Bearer {os.getenv('JOB_API_TOKEN_1', '')}",
                    'Content-Type': 'application/json'
                },
                'params': {
                    'limit': 10000,
                    'updated_since': self._get_last_import_date()
                },
                'enabled': os.getenv('JOB_API_1_ENABLED', 'true').lower() == 'true',
                'priority': 1
            },
            'csv_source_1': {
                'type': 'csv',
                'file_path': os.getenv('JOB_CSV_PATH_1', '/data/jobs/daily_jobs.csv'),
                'encoding': 'utf-8',
                'enabled': os.getenv('JOB_CSV_1_ENABLED', 'true').lower() == 'true',
                'priority': 2
            },
            'csv_source_2': {
                'type': 'csv',
                'file_path': os.getenv('JOB_CSV_PATH_2', '/data/jobs/partner_jobs.csv'),
                'encoding': 'shift_jis',
                'enabled': os.getenv('JOB_CSV_2_ENABLED', 'false').lower() == 'true',
                'priority': 3
            }
        }

    def _process_data_source(self, source_name: str, source_config: Dict) -> bool:
        """データソース別処理"""
        if not source_config.get('enabled', False):
            logger.info(f"データソーススキップ（無効）: {source_name}")
            return True

        try:
            # データ取得
            raw_data = None
            if source_config['type'] == 'api':
                raw_data = self._fetch_api_data(source_config)
            elif source_config['type'] == 'csv':
                raw_data = self._fetch_csv_data(source_config)
            else:
                logger.error(f"未対応のデータソースタイプ: {source_config['type']}")
                return False

            if raw_data is None or len(raw_data) == 0:
                logger.warning(f"データソースからデータ取得なし: {source_name}")
                self.import_stats['sources'][source_name] = {
                    'status': 'no_data',
                    'processed_count': 0
                }
                return True

            # データ正規化
            normalized_data = self._normalize_job_data(raw_data, source_name)

            # データ保存
            source_stats = self._save_job_data(normalized_data, source_name)

            self.import_stats['sources'][source_name] = {
                'status': 'success',
                'raw_count': len(raw_data),
                'processed_count': source_stats['processed'],
                'new_count': source_stats['new'],
                'updated_count': source_stats['updated'],
                'error_count': source_stats['errors']
            }

            return True

        except Exception as e:
            logger.error(f"データソース処理エラー ({source_name}): {e}")
            self.import_stats['sources'][source_name] = {
                'status': 'error',
                'error': str(e)
            }
            return False

    def _fetch_api_data(self, config: Dict) -> Optional[List[Dict]]:
        """API経由でのデータ取得"""
        try:
            url = config['url']
            headers = config.get('headers', {})
            params = config.get('params', {})

            logger.info(f"APIデータ取得開始: {url}")

            # タイムアウト設定付きリクエスト
            response = requests.get(
                url,
                headers=headers,
                params=params,
                timeout=300  # 5分
            )
            response.raise_for_status()

            data = response.json()

            # レスポンス形式に応じたデータ抽出
            if isinstance(data, dict):
                # {"jobs": [...]} 形式
                jobs_data = data.get('jobs', data.get('data', []))
            elif isinstance(data, list):
                # [...] 形式
                jobs_data = data
            else:
                logger.error(f"未対応のAPIレスポンス形式: {type(data)}")
                return None

            logger.info(f"APIデータ取得完了: {len(jobs_data)}件")
            return jobs_data

        except requests.exceptions.RequestException as e:
            logger.error(f"API取得エラー: {e}")
            return None
        except Exception as e:
            logger.error(f"APIデータ処理エラー: {e}")
            return None

    def _fetch_csv_data(self, config: Dict) -> Optional[List[Dict]]:
        """CSV経由でのデータ取得"""
        try:
            file_path = config['file_path']
            encoding = config.get('encoding', 'utf-8')

            if not os.path.exists(file_path):
                logger.warning(f"CSVファイルが見つかりません: {file_path}")
                return []

            logger.info(f"CSVデータ取得開始: {file_path}")

            # pandas でCSV読み込み
            df = pd.read_csv(file_path, encoding=encoding)

            # NaN値を空文字に変換
            df = df.fillna('')

            # 辞書リストに変換
            jobs_data = df.to_dict('records')

            logger.info(f"CSVデータ取得完了: {len(jobs_data)}件")
            return jobs_data

        except Exception as e:
            logger.error(f"CSV取得エラー ({file_path}): {e}")
            return None

    def _normalize_job_data(self, raw_data: List[Dict], source_name: str) -> List[Dict]:
        """求人データ正規化"""
        try:
            normalized_jobs = []

            for raw_job in raw_data:
                try:
                    # データソース別のマッピング
                    normalized_job = self._map_job_fields(raw_job, source_name)

                    # 必須フィールド検証
                    if not self._validate_job_data(normalized_job):
                        continue

                    # 重複チェック用のハッシュ生成
                    normalized_job['data_hash'] = self._generate_job_hash(normalized_job)

                    normalized_jobs.append(normalized_job)

                except Exception as e:
                    logger.error(f"求人データ正規化エラー: {e}")
                    continue

            logger.info(f"求人データ正規化完了: {len(normalized_jobs)}件")
            return normalized_jobs

        except Exception as e:
            logger.error(f"求人データ正規化処理エラー: {e}")
            return []

    def _map_job_fields(self, raw_job: Dict, source_name: str) -> Dict:
        """データソース別フィールドマッピング"""
        # 共通マッピング
        base_mapping = {
            'import_from': source_name,
            'application_name': raw_job.get('title', raw_job.get('job_title', '')),
            'company_name': raw_job.get('company', raw_job.get('company_name', '')),
            'job_contents': raw_job.get('description', raw_job.get('job_description', '')),
            'salary': raw_job.get('salary_text', raw_job.get('salary', '')),
            'min_salary': self._parse_salary(raw_job.get('min_salary', raw_job.get('salary_min', 0))),
            'max_salary': self._parse_salary(raw_job.get('max_salary', raw_job.get('salary_max', 0))),
            'area': raw_job.get('location', raw_job.get('area', '')),
            'pref_cd': self._parse_int(raw_job.get('prefecture_code', raw_job.get('pref_cd'))),
            'city_cd': self._parse_int(raw_job.get('city_code', raw_job.get('city_cd'))),
            'employment_type_cd': self._parse_int(raw_job.get('employment_type', raw_job.get('employment_type_cd', 1))),
            'occupation_cd1': self._parse_int(raw_job.get('job_category_1', raw_job.get('occupation_cd1'))),
            'occupation_cd2': self._parse_int(raw_job.get('job_category_2', raw_job.get('occupation_cd2'))),
            'fee': self._parse_int(raw_job.get('fee', raw_job.get('commission', 0))),
            'url': raw_job.get('apply_url', raw_job.get('url', '')),
            'welfare': raw_job.get('benefits', raw_job.get('welfare', '')),
            'hours': raw_job.get('working_hours', raw_job.get('hours', '')),
            'requirement': raw_job.get('requirements', raw_job.get('requirement', '')),
            'is_delivery': True,  # インポート時点では配信対象とする
            'reg_date': datetime.utcnow(),
            'mod_date': datetime.utcnow()
        }

        # データソース固有のマッピング調整
        if source_name == 'api_source_1':
            # API固有の調整
            base_mapping.update({
                'client_cd': raw_job.get('client_id', ''),
                'endcl_cd': raw_job.get('company_id', ''),
                'application_cd': raw_job.get('job_id', '')
            })
        elif 'csv_source' in source_name:
            # CSV固有の調整
            base_mapping.update({
                'client_cd': raw_job.get('クライアントコード', raw_job.get('client_cd', '')),
                'endcl_cd': raw_job.get('企業コード', raw_job.get('company_cd', '')),
                'application_cd': raw_job.get('求人コード', raw_job.get('job_cd', ''))
            })

        return base_mapping

    def _validate_job_data(self, job_data: Dict) -> bool:
        """求人データ検証"""
        required_fields = ['application_name', 'company_name']

        for field in required_fields:
            if not job_data.get(field):
                logger.debug(f"必須フィールド不足: {field}")
                return False

        # 時給の妥当性チェック
        min_salary = job_data.get('min_salary', 0)
        max_salary = job_data.get('max_salary', 0)

        if min_salary > 0 and max_salary > 0 and min_salary > max_salary:
            logger.debug("時給範囲が不正")
            return False

        return True

    def _save_job_data(self, jobs_data: List[Dict], source_name: str) -> Dict:
        """求人データ保存"""
        stats = {
            'processed': 0,
            'new': 0,
            'updated': 0,
            'errors': 0
        }

        try:
            # バッチサイズでの分割処理
            batch_size = 1000
            for i in range(0, len(jobs_data), batch_size):
                batch = jobs_data[i:i + batch_size]
                batch_stats = self._process_job_batch(batch, source_name)

                stats['processed'] += batch_stats['processed']
                stats['new'] += batch_stats['new']
                stats['updated'] += batch_stats['updated']
                stats['errors'] += batch_stats['errors']

                # 進捗更新
                self.checkpoint.update_progress(
                    processed_jobs=batch_stats['processed']
                )

            # 統計更新
            self.import_stats['total_processed'] += stats['processed']
            self.import_stats['new_jobs'] += stats['new']
            self.import_stats['updated_jobs'] += stats['updated']
            self.import_stats['error_jobs'] += stats['errors']

            return stats

        except Exception as e:
            logger.error(f"求人データ保存エラー: {e}")
            stats['errors'] = len(jobs_data)
            return stats

    def _process_job_batch(self, jobs_batch: List[Dict], source_name: str) -> Dict:
        """求人バッチ処理"""
        batch_stats = {
            'processed': 0,
            'new': 0,
            'updated': 0,
            'errors': 0
        }

        try:
            # 既存求人の確認（application_cd ベース）
            application_cds = [job.get('application_cd') for job in jobs_batch if job.get('application_cd')]

            existing_jobs = {}
            if application_cds:
                existing_query = self.db.query(Jobs).filter(
                    Jobs.application_cd.in_(application_cds)
                )
                for existing_job in existing_query:
                    existing_jobs[existing_job.application_cd] = existing_job

            # 各求人を処理
            for job_data in jobs_batch:
                try:
                    application_cd = job_data.get('application_cd')
                    existing_job = existing_jobs.get(application_cd)

                    if existing_job:
                        # 更新処理
                        updated = self._update_existing_job(existing_job, job_data)
                        if updated:
                            batch_stats['updated'] += 1
                    else:
                        # 新規作成
                        created = self._create_new_job(job_data)
                        if created:
                            batch_stats['new'] += 1

                    batch_stats['processed'] += 1

                except Exception as e:
                    logger.error(f"個別求人処理エラー: {e}")
                    batch_stats['errors'] += 1

            # コミット
            self.db.commit()

            return batch_stats

        except Exception as e:
            logger.error(f"求人バッチ処理エラー: {e}")
            self.db.rollback()
            batch_stats['errors'] = len(jobs_batch)
            return batch_stats

    def _create_new_job(self, job_data: Dict) -> bool:
        """新規求人作成"""
        try:
            # Jobsテーブルへの挿入
            job = Jobs(**{
                key: value for key, value in job_data.items()
                if hasattr(Jobs, key) and value is not None
            })

            self.db.add(job)
            self.db.flush()  # job_id を取得するため

            # JobsMatchRaw テーブルへの挿入
            match_data = {
                'job_id': job.job_id,
                'client_cd': job_data.get('client_cd'),
                'endcl_cd': job_data.get('endcl_cd'),
                'occupation_cd1': job_data.get('occupation_cd1'),
                'occupation_cd2': job_data.get('occupation_cd2'),
                'min_salary': job_data.get('min_salary'),
                'max_salary': job_data.get('max_salary'),
                'pref_cd': job_data.get('pref_cd'),
                'city_cd': job_data.get('city_cd'),
                'employment_type_cd': job_data.get('employment_type_cd'),
                'fee': job_data.get('fee'),
                'is_delivery': job_data.get('is_delivery', True)
            }

            job_match = JobsMatchRaw(**{
                key: value for key, value in match_data.items()
                if hasattr(JobsMatchRaw, key) and value is not None
            })

            self.db.add(job_match)

            # JobsContentsRaw テーブルへの挿入
            content_data = {
                'job_id': job.job_id,
                'application_name': job_data.get('application_name'),
                'company_name': job_data.get('company_name'),
                'salary': job_data.get('salary'),
                'hours': job_data.get('hours'),
                'endcl_name': job_data.get('company_name')
            }

            job_content = JobsContentsRaw(**{
                key: value for key, value in content_data.items()
                if hasattr(JobsContentsRaw, key) and value is not None
            })

            self.db.add(job_content)

            return True

        except Exception as e:
            logger.error(f"新規求人作成エラー: {e}")
            return False

    def _update_existing_job(self, existing_job: Jobs, job_data: Dict) -> bool:
        """既存求人更新"""
        try:
            updated = False

            # 更新対象フィールド
            update_fields = [
                'application_name', 'company_name', 'job_contents',
                'salary', 'min_salary', 'max_salary', 'welfare',
                'hours', 'requirement', 'fee'
            ]

            for field in update_fields:
                new_value = job_data.get(field)
                if new_value and getattr(existing_job, field) != new_value:
                    setattr(existing_job, field, new_value)
                    updated = True

            if updated:
                existing_job.mod_date = datetime.utcnow()

            return updated

        except Exception as e:
            logger.error(f"既存求人更新エラー: {e}")
            return False

    def _update_derived_tables(self):
        """派生テーブルの更新"""
        try:
            logger.info("派生テーブル更新開始")

            # job_enrichment テーブルの初期化
            self._initialize_job_enrichment()

            # マスターデータとの結合更新
            self._update_master_data_joins()

            logger.info("派生テーブル更新完了")

        except Exception as e:
            logger.error(f"派生テーブル更新エラー: {e}")

    def _initialize_job_enrichment(self):
        """job_enrichment テーブル初期化"""
        try:
            # 本日取り込まれた求人のenrichmentレコード作成
            query = text("""
                INSERT INTO job_enrichment (
                    job_id,
                    basic_score,
                    seo_score,
                    needs_categories,
                    feature_extraction_completed,
                    created_at
                )
                SELECT
                    j.job_id,
                    0 as basic_score,
                    0 as seo_score,
                    '[]'::jsonb as needs_categories,
                    false as feature_extraction_completed,
                    NOW() as created_at
                FROM jobs j
                LEFT JOIN job_enrichment je ON j.job_id = je.job_id
                WHERE j.reg_date >= CURRENT_DATE
                    AND je.job_id IS NULL
                ON CONFLICT (job_id) DO NOTHING
            """)

            result = self.db.execute(query)
            self.db.commit()

            logger.info(f"job_enrichment 初期化完了: {result.rowcount}件")

        except Exception as e:
            logger.error(f"job_enrichment 初期化エラー: {e}")
            self.db.rollback()

    def _update_master_data_joins(self):
        """マスターデータとの結合情報更新"""
        try:
            # 都道府県・市区町村名の更新
            query = text("""
                UPDATE jobs
                SET
                    area_address = COALESCE(pm.pref_name, '') || COALESCE(cm.city_name, ''),
                    mod_date = NOW()
                FROM prefecture_master pm, city_master cm
                WHERE jobs.pref_cd = pm.pref_cd
                    AND jobs.city_cd = cm.city_cd
                    AND jobs.reg_date >= CURRENT_DATE
                    AND (jobs.area_address IS NULL OR jobs.area_address = '')
            """)

            result = self.db.execute(query)
            self.db.commit()

            logger.info(f"マスターデータ結合更新完了: {result.rowcount}件")

        except Exception as e:
            logger.error(f"マスターデータ結合更新エラー: {e}")
            self.db.rollback()

    def _get_last_import_date(self) -> str:
        """最終取込日時取得"""
        try:
            # 昨日の日付を返す（差分取込用）
            yesterday = datetime.now() - timedelta(days=1)
            return yesterday.isoformat()
        except:
            return (datetime.now() - timedelta(days=1)).isoformat()

    def _parse_salary(self, value) -> Optional[int]:
        """給与値のパース"""
        try:
            if value is None or value == '':
                return None
            return int(float(str(value)))
        except:
            return None

    def _parse_int(self, value) -> Optional[int]:
        """整数値のパース"""
        try:
            if value is None or value == '':
                return None
            return int(float(str(value)))
        except:
            return None

    def _generate_job_hash(self, job_data: Dict) -> str:
        """求人データのハッシュ生成（重複チェック用）"""
        try:
            # 重複チェック用のキーフィールド
            key_fields = [
                job_data.get('application_name', ''),
                job_data.get('company_name', ''),
                job_data.get('salary', ''),
                str(job_data.get('pref_cd', 0)),
                str(job_data.get('city_cd', 0))
            ]

            key_string = '|'.join(key_fields)
            return hashlib.md5(key_string.encode('utf-8')).hexdigest()

        except Exception as e:
            logger.error(f"ハッシュ生成エラー: {e}")
            return ''

    def _log_import_statistics(self):
        """インポート統計のログ出力"""
        logger.info("=== 求人データ取込統計 ===")
        logger.info(f"総処理件数: {self.import_stats['total_processed']}")
        logger.info(f"新規件数: {self.import_stats['new_jobs']}")
        logger.info(f"更新件数: {self.import_stats['updated_jobs']}")
        logger.info(f"エラー件数: {self.import_stats['error_jobs']}")

        for source_name, source_stats in self.import_stats['sources'].items():
            logger.info(f"データソース {source_name}: {source_stats}")

    def get_import_statistics(self) -> Dict:
        """インポート統計取得"""
        return self.import_stats.copy()