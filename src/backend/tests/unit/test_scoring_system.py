"""
スコアリングシステム統合テスト
基礎・SEO・パーソナライズスコア計算のテスト
"""

import pytest
import uuid
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session

from app.services.scoring import (
    BasicScoreCalculator,
    SEOScoreCalculator,
    PersonalizedScoreCalculator,
    ScoreIntegrator
)
from app.services.scoring.master_data_integration import MasterDataIntegrator


class TestBasicScoreCalculator:
    """基礎スコア計算テスト"""

    def test_calculate_basic_scores_success(self, mock_db_session):
        """基礎スコア計算正常ケース"""
        calculator = BasicScoreCalculator(mock_db_session)

        # モックデータ設定
        mock_db_session.execute.return_value.fetchall.return_value = [
            {
                'job_id': 1,
                'endcl_cd': 'COMP001',
                'min_salary': 1200,
                'max_salary': 1500,
                'fee': 1000,
                'employment_type_cd': 1,
                'pref_cd': 13,
                'city_cd': 1301,
                'is_delivery': True,
                'match_fee': None,
                'match_is_delivery': None,
                'effective_fee': 1000,
                'effective_is_delivery': True
            }
        ]

        # エリア統計モック
        with patch.object(calculator, '_get_area_statistics') as mock_area_stats:
            mock_area_stats.return_value = {
                (13, 1301): {
                    'avg_salary': 1300,
                    'std_salary': 200,
                    'job_count': 100
                }
            }

            # 企業人気度モック
            with patch.object(calculator, '_get_company_popularity') as mock_popularity:
                mock_popularity.return_value = {
                    'COMP001': {
                        'views_360d': 1000,
                        'applications_360d': 150,
                        'application_rate': 0.15
                    }
                }

                scores = calculator.calculate_basic_scores([1])

                assert len(scores) == 1
                assert 1 in scores
                assert 0 <= scores[1] <= 100

    def test_filter_jobs_by_employment_type(self, mock_db_session):
        """求人フィルタリングテスト"""
        calculator = BasicScoreCalculator(mock_db_session)

        import pandas as pd
        jobs_df = pd.DataFrame([
            {'job_id': 1, 'employment_type_cd': 1, 'effective_fee': 600, 'effective_is_delivery': True},
            {'job_id': 2, 'employment_type_cd': 5, 'effective_fee': 1000, 'effective_is_delivery': True},  # 除外対象
            {'job_id': 3, 'employment_type_cd': 3, 'effective_fee': 400, 'effective_is_delivery': True},  # fee不足で除外
        ])

        filtered = calculator._filter_jobs(jobs_df)

        assert len(filtered) == 1
        assert filtered.iloc[0]['job_id'] == 1

    def test_salary_score_calculation(self, mock_db_session):
        """時給スコア計算テスト"""
        calculator = BasicScoreCalculator(mock_db_session)

        import pandas as pd
        job = pd.Series({
            'min_salary': 1500,
            'max_salary': 1800,
            'pref_cd': 13,
            'city_cd': 1301
        })

        area_stats = {
            (13, 1301): {
                'avg_salary': 1300,
                'std_salary': 200
            }
        }

        score = calculator._calculate_salary_score(job, area_stats)
        assert 0 <= score <= 100
        assert score > 50  # 平均より高い時給なのでスコアが高い


class TestSEOScoreCalculator:
    """SEOスコア計算テスト"""

    def test_calculate_seo_scores_success(self, mock_db_session):
        """SEOスコア計算正常ケース"""
        calculator = SEOScoreCalculator(mock_db_session)

        # 求人データモック
        mock_db_session.execute.return_value.fetchall.return_value = [
            {
                'job_id': 1,
                'application_name': 'コンビニスタッフ募集',
                'job_contents': 'レジ業務、品出し',
                'job_contents_detail': '接客、清掃業務',
                'company_name': 'テストコンビニ',
                'welfare': '交通費支給',
                'content_application_name': None,
                'content_company_name': None
            }
        ]

        # キーワードデータモック
        with patch.object(calculator, '_get_keywords_data') as mock_keywords:
            mock_keywords.return_value = {
                1: {
                    'keyword': 'コンビニ',
                    'search_volume': 5000,
                    'keyword_difficulty': 45,
                    'cpc': 80,
                    'competitive_density': 0.6,
                    'trends': None,
                    'serp_features': None
                }
            }

            with patch.object(calculator, '_prepare_keyword_patterns') as mock_patterns:
                import re
                mock_patterns.return_value = {
                    1: re.compile(r'\bコンビニ\b', re.IGNORECASE)
                }

                scores = calculator.calculate_seo_scores([1])

                assert len(scores) == 1
                assert 1 in scores
                assert scores[1] > 0  # キーワードマッチするのでスコア有り

    def test_keyword_matching_logic(self, mock_db_session):
        """キーワードマッチングロジックテスト"""
        calculator = SEOScoreCalculator(mock_db_session)

        search_texts = {
            'application_name': 'カフェスタッフ募集',
            'job_contents': 'コーヒー作成、接客業務',
            'job_contents_detail': '',
            'company_name': 'スターバックス',
            'welfare': '社員割引'
        }

        keywords_data = {
            1: {'keyword': 'カフェ', 'search_volume': 3000, 'keyword_difficulty': 40, 'cpc': 60}
        }

        import re
        keyword_patterns = {
            1: re.compile(r'\bカフェ\b', re.IGNORECASE)
        }

        matches = calculator._find_keyword_matches(search_texts, keywords_data, keyword_patterns)

        assert len(matches) == 1
        assert matches[0]['keyword'] == 'カフェ'
        assert 'application_name' in matches[0]['field_matches']


class TestPersonalizedScoreCalculator:
    """パーソナライズスコア計算テスト"""

    def test_content_based_scoring_for_new_user(self, mock_db_session):
        """新規ユーザーのコンテンツベースフィルタリングテスト"""
        calculator = PersonalizedScoreCalculator(mock_db_session)
        user_id = uuid.uuid4()

        # 行動履歴なし（新規ユーザー）
        with patch.object(calculator, '_get_user_behavior') as mock_behavior:
            mock_behavior.return_value = []

            with patch.object(calculator, '_calculate_content_based_scores') as mock_content:
                mock_content.return_value = {1: 60.0, 2: 75.0}

                scores = calculator.calculate_personalized_scores(user_id, [1, 2])

                assert len(scores) == 2
                assert scores[1] == 60.0
                assert scores[2] == 75.0

    def test_profile_similarity_calculation(self, mock_db_session):
        """プロファイル類似度計算テスト"""
        calculator = PersonalizedScoreCalculator(mock_db_session)

        profile1 = {
            'applied_occupation_cd1s': {1, 2},
            'applied_pref_cds': {13, 14},
            'applied_employment_type_cds': {1, 3}
        }

        profile2 = {
            'applied_occupation_cd1s': {1, 3},  # 1つ共通
            'applied_pref_cds': {13},           # 1つ共通
            'applied_employment_type_cds': {1}   # 1つ共通
        }

        similarity = calculator._calculate_profile_similarity(profile1, profile2)
        assert 0 <= similarity <= 1
        assert similarity > 0  # 共通要素があるので類似度有り


class TestScoreIntegrator:
    """スコア統合テスト"""

    def test_integrated_score_calculation(self, mock_db_session):
        """統合スコア計算テスト"""
        integrator = ScoreIntegrator(mock_db_session)
        user_id = uuid.uuid4()

        # 各スコア計算機をモック
        with patch.object(integrator.basic_calculator, 'calculate_basic_scores') as mock_basic:
            mock_basic.return_value = {1: 70.0}

            with patch.object(integrator.seo_calculator, 'calculate_seo_scores') as mock_seo:
                mock_seo.return_value = {1: 60.0}

                with patch.object(integrator.personalized_calculator, 'calculate_personalized_scores') as mock_personal:
                    mock_personal.return_value = {1: 80.0}

                    with patch.object(integrator, '_determine_user_type') as mock_user_type:
                        mock_user_type.return_value = 'active_user'

                        scores = integrator.calculate_integrated_scores(user_id, [1])

                        assert len(scores) == 1
                        assert 1 in scores

                        result = scores[1]
                        assert 'final_score' in result
                        assert 'basic_score' in result
                        assert 'seo_score' in result
                        assert 'personalized_score' in result
                        assert 'weights_used' in result
                        assert 0 <= result['final_score'] <= 100

    def test_user_type_determination(self, mock_db_session):
        """ユーザータイプ判定テスト"""
        integrator = ScoreIntegrator(mock_db_session)
        user_id = uuid.uuid4()

        # モッククエリ結果
        mock_result = Mock()
        mock_result.fetchone.return_value = Mock(
            total_applications=15,
            profile_updated_at=None,
            first_application_at=None,
            recent_actions=25
        )
        mock_db_session.execute.return_value = mock_result

        user_type = integrator._determine_user_type(user_id)
        assert user_type in ['new_user', 'active_user', 'experienced_user']

    def test_adaptive_weights_selection(self, mock_db_session):
        """適応的重み選択テスト"""
        integrator = ScoreIntegrator(mock_db_session)

        # 新規ユーザー
        weights_new = integrator._get_adaptive_weights('new_user')
        assert weights_new['personalized_score'] == 0.15  # 低い重み

        # 経験豊富なユーザー
        weights_exp = integrator._get_adaptive_weights('experienced_user')
        assert weights_exp['personalized_score'] == 0.55  # 高い重み


class TestMasterDataIntegrator:
    """マスターデータ統合テスト"""

    def test_prefecture_master_retrieval(self, mock_db_session):
        """都道府県マスター取得テスト"""
        integrator = MasterDataIntegrator(mock_db_session)

        # モックデータ
        mock_result = Mock()
        mock_result.fetchall.return_value = [
            Mock(pref_cd=13, pref_name='東京都', region_name='関東', is_major_city=True, population_rank=1)
        ]
        mock_db_session.execute.return_value = mock_result

        prefectures = integrator.get_prefecture_master()

        assert 13 in prefectures
        assert prefectures[13]['pref_name'] == '東京都'

    def test_needs_categorization(self, mock_db_session):
        """ニーズカテゴリ分類テスト"""
        integrator = MasterDataIntegrator(mock_db_session)

        job_data = {
            'application_name': '日払いOK！コンビニスタッフ',
            'job_contents': '未経験歓迎、研修あり',
            'welfare': '交通費支給',
            'min_salary': 1200,
            'max_salary': 1500,
            'inexperience_flg': True
        }

        categories = integrator.categorize_job_by_needs(job_data)

        assert 'daily_payment' in categories  # 日払いキーワード
        assert 'inexperienced_welcome' in categories  # 未経験フラグ + キーワード

    def test_cache_functionality(self, mock_db_session):
        """キャッシュ機能テスト"""
        integrator = MasterDataIntegrator(mock_db_session)

        # 初回取得
        mock_result = Mock()
        mock_result.fetchall.return_value = []
        mock_db_session.execute.return_value = mock_result

        data1 = integrator.get_prefecture_master()

        # キャッシュから取得（DB未アクセス）
        mock_db_session.reset_mock()
        data2 = integrator.get_prefecture_master()

        assert data1 == data2
        assert not mock_db_session.execute.called  # キャッシュから取得されたのでDB未アクセス


@pytest.fixture
def mock_db_session():
    """DBセッションモックフィクスチャ"""
    session = Mock(spec=Session)
    return session


# 統合テストケース
class TestScoringSystemIntegration:
    """スコアリングシステム統合テスト"""

    def test_full_scoring_pipeline(self, mock_db_session):
        """完全なスコアリングパイプラインテスト"""
        user_id = uuid.uuid4()
        job_ids = [1, 2, 3]

        # 実際のワークフロー模擬
        integrator = ScoreIntegrator(mock_db_session)

        # 全計算機にモックデータ設定
        with patch.object(integrator.basic_calculator, 'calculate_basic_scores') as mock_basic, \
             patch.object(integrator.seo_calculator, 'calculate_seo_scores') as mock_seo, \
             patch.object(integrator.personalized_calculator, 'calculate_personalized_scores') as mock_personal, \
             patch.object(integrator, '_determine_user_type') as mock_user_type:

            mock_basic.return_value = {1: 65.0, 2: 70.0, 3: 80.0}
            mock_seo.return_value = {1: 40.0, 2: 60.0, 3: 20.0}
            mock_personal.return_value = {1: 75.0, 2: 85.0, 3: 60.0}
            mock_user_type.return_value = 'active_user'

            # 統合スコア計算実行
            results = integrator.calculate_integrated_scores(user_id, job_ids)

            # 結果検証
            assert len(results) == 3
            for job_id in job_ids:
                assert job_id in results
                result = results[job_id]
                assert 0 <= result['final_score'] <= 100
                assert result['user_type'] == 'active_user'

                # 各コンポーネントスコアが含まれていることを確認
                assert 'basic_score' in result
                assert 'seo_score' in result
                assert 'personalized_score' in result