import pytest
import json
from httpx import AsyncClient
from app.main import app
from app.core.security import create_access_token
from app.models import (
    Job, Company, Occupation, Prefecture, City, JobFeature,
    User, UserAction, UserPreference, Application, Favorite
)
from app.models.enums import (
    EmploymentType, Gender, AgeRange, Status, ActionType, ApplicationStatus
)
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock


@pytest.mark.asyncio
class TestRecommendationAPI:
    """求人レコメンドAPI統合テスト"""

    @pytest.fixture
    async def client(self):
        async with AsyncClient(app=app, base_url="http://testserver") as ac:
            yield ac

    @pytest.fixture
    async def authenticated_user_token(self, client, test_user):
        token = create_access_token(subject=str(test_user.user_id))
        return token

    @pytest.fixture
    async def test_jobs_with_variety(self, db):
        """多様なテスト用求人データ"""
        # 企業作成
        companies = []
        for i in range(3):
            company = Company(
                company_id=i + 1,
                company_name=f"テスト企業{i + 1}",
                industry_category=["IT・通信", "金融・保険", "製造業"][i],
                employee_count="100-299人",
                capital=10000000,
                business_outline=f"企業{i + 1}の事業内容",
                website_url=f"https://company{i + 1}.com",
                status=Status.ACTIVE,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            companies.append(company)
            db.add(company)

        prefecture = db.query(Prefecture).first()
        city = db.query(City).filter_by(prefecture_id=prefecture.prefecture_id).first()
        occupations = db.query(Occupation).limit(3).all()

        # 求人作成
        jobs = []
        job_configs = [
            {
                "title": "Webエンジニア",
                "employment_type": EmploymentType.FULL_TIME,
                "salary_min": 3000000,
                "salary_max": 5000000,
                "features": ["リモートワーク", "フレックスタイム"]
            },
            {
                "title": "データアナリスト",
                "employment_type": EmploymentType.FULL_TIME,
                "salary_min": 4000000,
                "salary_max": 6000000,
                "features": ["駅近", "研修充実"]
            },
            {
                "title": "営業職",
                "employment_type": EmploymentType.PART_TIME,
                "salary_min": 1200,
                "salary_max": 1500,
                "features": ["未経験OK", "交通費支給"]
            },
            {
                "title": "マーケティング",
                "employment_type": EmploymentType.FULL_TIME,
                "salary_min": 3500000,
                "salary_max": 5500000,
                "features": ["リモートワーク", "副業OK"]
            },
            {
                "title": "カスタマーサポート",
                "employment_type": EmploymentType.PART_TIME,
                "salary_min": 1000,
                "salary_max": 1300,
                "features": ["未経験OK", "駅近"]
            }
        ]

        for i, config in enumerate(job_configs):
            job = Job(
                job_id=i + 1,
                company_id=companies[i % 3].company_id,
                title=config["title"],
                description=f"{config['title']}の詳細説明",
                employment_type=config["employment_type"],
                prefecture_id=prefecture.prefecture_id,
                city_id=city.city_id,
                station_name="テスト駅",
                salary_min=config["salary_min"],
                salary_max=config["salary_max"],
                salary_description="月給" if config["employment_type"] == EmploymentType.FULL_TIME else "時給",
                work_hours="9:00-18:00" if config["employment_type"] == EmploymentType.FULL_TIME else "シフト制",
                break_time="12:00-13:00",
                vacation_days="土日祝",
                benefits="社会保険完備",
                qualification_required="不問",
                qualification_preferred="要相談",
                application_method="Web応募",
                selection_process="書類選考→面接",
                contact_info="hr@example.com",
                occupation_id=occupations[i % len(occupations)].occupation_id,
                status=Status.ACTIVE,
                is_featured=i == 0,
                views_count=100 - (i * 10),
                applications_count=20 - (i * 3),
                created_at=datetime.now() - timedelta(days=i),
                updated_at=datetime.now() - timedelta(days=i),
                expires_at=datetime.now() + timedelta(days=30)
            )
            jobs.append(job)
            db.add(job)

            # 求人特徴追加
            for feature_name in config["features"]:
                feature = JobFeature(
                    job_id=job.job_id,
                    feature_name=feature_name,
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                db.add(feature)

        db.commit()
        return jobs

    @pytest.fixture
    async def user_with_preferences(self, test_user, db):
        """設定済みユーザー（推薦テスト用）"""
        # ユーザー設定
        preferences = [
            UserPreference(
                user_id=test_user.user_id,
                preference_key="preferred_employment_type",
                preference_value=EmploymentType.FULL_TIME.value,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            UserPreference(
                user_id=test_user.user_id,
                preference_key="preferred_salary_min",
                preference_value="3000000",
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            UserPreference(
                user_id=test_user.user_id,
                preference_key="preferred_features",
                preference_value=json.dumps(["リモートワーク", "フレックスタイム"]),
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
        ]

        for pref in preferences:
            db.add(pref)

        db.commit()
        return test_user

    async def test_get_personalized_recommendations(self, client, authenticated_user_token, test_jobs_with_variety, user_with_preferences):
        """パーソナライズドレコメンド取得テスト"""
        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 3},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3
        assert all("job_id" in job for job in data)
        assert all("recommendation_score" in job for job in data)
        assert all("recommendation_reason" in job for job in data)

        # スコアの降順でソートされていることを確認
        for i in range(len(data) - 1):
            assert data[i]["recommendation_score"] >= data[i + 1]["recommendation_score"]

    async def test_get_recommendations_for_new_user(self, client, db):
        """新規ユーザー向けレコメンドテスト"""
        # 新しいユーザーを作成
        new_user = User(
            user_id=999,
            email="newuser@example.com",
            hashed_password="hashed_password",
            age_range="25-29",
            gender="男性",
            is_active=True,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(new_user)
        db.commit()

        token = create_access_token(subject=str(new_user.user_id))

        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 5},
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 5

        # 新規ユーザーの場合は人気求人や新着求人が推薦される
        for job in data:
            assert job["recommendation_reason"] in [
                "人気の求人です",
                "新着求人です",
                "おすすめ求人です"
            ]

    async def test_get_similar_jobs(self, client, authenticated_user_token, test_jobs_with_variety):
        """類似求人取得テスト"""
        base_job_id = test_jobs_with_variety[0].job_id

        response = await client.get(
            f"/api/v1/recommendations/similar/{base_job_id}",
            params={"limit": 3},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

        # 基準求人は含まれない
        for job in data:
            assert job["job_id"] != base_job_id

        # 類似度スコアが含まれる
        for job in data:
            assert "similarity_score" in job
            assert 0 <= job["similarity_score"] <= 1

    async def test_get_similar_jobs_not_found(self, client, authenticated_user_token):
        """存在しない求人での類似求人取得テスト"""
        response = await client.get(
            "/api/v1/recommendations/similar/99999",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 404
        error_data = response.json()
        assert error_data["detail"] == "Job not found"

    async def test_get_trending_jobs(self, client, authenticated_user_token, test_jobs_with_variety):
        """トレンド求人取得テスト"""
        response = await client.get(
            "/api/v1/recommendations/trending",
            params={"limit": 3}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

        # トレンドスコアが含まれる
        for job in data:
            assert "trending_score" in job
            assert job["trending_score"] > 0

        # トレンドスコアの降順でソート
        for i in range(len(data) - 1):
            assert data[i]["trending_score"] >= data[i + 1]["trending_score"]

    async def test_recommendation_with_user_actions(self, client, authenticated_user_token, test_jobs_with_variety, test_user, db):
        """ユーザーアクション履歴を考慮したレコメンドテスト"""
        # ユーザーアクション履歴を作成
        actions = [
            UserAction(
                user_id=test_user.user_id,
                action_type=ActionType.JOB_VIEW,
                target_id=test_jobs_with_variety[0].job_id,  # Webエンジニア
                target_type="job",
                created_at=datetime.now() - timedelta(days=1),
                updated_at=datetime.now() - timedelta(days=1)
            ),
            UserAction(
                user_id=test_user.user_id,
                action_type=ActionType.JOB_VIEW,
                target_id=test_jobs_with_variety[1].job_id,  # データアナリスト
                target_type="job",
                created_at=datetime.now() - timedelta(days=2),
                updated_at=datetime.now() - timedelta(days=2)
            ),
            UserAction(
                user_id=test_user.user_id,
                action_type=ActionType.JOB_FAVORITE,
                target_id=test_jobs_with_variety[0].job_id,
                target_type="job",
                created_at=datetime.now() - timedelta(days=3),
                updated_at=datetime.now() - timedelta(days=3)
            )
        ]

        for action in actions:
            db.add(action)
        db.commit()

        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 5},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # 閲覧・お気に入り履歴に基づいた推薦が含まれる
        recommendation_reasons = [job["recommendation_reason"] for job in data]
        assert any("閲覧履歴" in reason or "お気に入り" in reason for reason in recommendation_reasons)

    async def test_recommendation_with_applications(self, client, authenticated_user_token, test_jobs_with_variety, test_user, db):
        """応募履歴を考慮したレコメンドテスト"""
        # 応募履歴を作成
        application = Application(
            application_id=1,
            job_id=test_jobs_with_variety[0].job_id,
            user_id=test_user.user_id,
            cover_letter="応募文",
            resume_url="https://example.com/resume.pdf",
            status=ApplicationStatus.APPLIED,
            applied_at=datetime.now() - timedelta(days=1),
            created_at=datetime.now() - timedelta(days=1),
            updated_at=datetime.now() - timedelta(days=1)
        )
        db.add(application)
        db.commit()

        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 5},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # 応募済み求人は推薦から除外される
        recommended_job_ids = [job["job_id"] for job in data]
        assert test_jobs_with_variety[0].job_id not in recommended_job_ids

    async def test_recommendation_caching(self, client, authenticated_user_token, test_jobs_with_variety):
        """レコメンド結果のキャッシングテスト"""
        # 1回目のリクエスト
        response1 = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 3},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        # 2回目のリクエスト（短時間内）
        response2 = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 3},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response1.status_code == 200
        assert response2.status_code == 200

        # キャッシュヘッダーが設定されていることを確認
        assert "cache-control" in response2.headers

    async def test_recommendation_diversity(self, client, authenticated_user_token, test_jobs_with_variety):
        """レコメンド結果の多様性テスト"""
        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 5, "diversity": True},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # 異なる職種や業界が含まれていることを確認
        job_titles = [job["title"] for job in data]
        unique_titles = set(job_titles)
        assert len(unique_titles) >= min(3, len(data))  # 少なくとも3種類の職種

    async def test_recommendation_filtering(self, client, authenticated_user_token, test_jobs_with_variety):
        """レコメンド結果フィルタリングテスト"""
        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={
                "limit": 5,
                "employment_type": EmploymentType.FULL_TIME.value,
                "min_salary": 3000000
            },
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()

        # フィルター条件を満たしていることを確認
        for job in data:
            assert job["employment_type"] == EmploymentType.FULL_TIME.value
            assert job["salary_min"] >= 3000000

    @patch("app.services.recommendation_service.MLRecommendationEngine")
    async def test_ml_recommendation_fallback(self, mock_ml_engine, client, authenticated_user_token, test_jobs_with_variety):
        """ML推薦エンジンフォールバックテスト"""
        # ML推薦エンジンでエラーを発生させる
        mock_ml_engine.return_value.get_recommendations.side_effect = Exception("ML service unavailable")

        response = await client.get(
            "/api/v1/recommendations/personalized",
            params={"limit": 3},
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0  # フォールバック推薦が動作

        # フォールバック理由が含まれる
        for job in data:
            assert "フォールバック" in job["recommendation_reason"] or "代替" in job["recommendation_reason"]

    async def test_recommendation_analytics(self, client, authenticated_user_token, test_jobs_with_variety):
        """推薦分析データ取得テスト"""
        response = await client.get(
            "/api/v1/recommendations/analytics",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "recommendation_stats" in data
        assert "user_preferences" in data
        assert "popular_features" in data

    async def test_recommendation_feedback(self, client, authenticated_user_token, test_jobs_with_variety):
        """推薦フィードバックテスト"""
        job_id = test_jobs_with_variety[0].job_id
        feedback_data = {
            "rating": 4,
            "feedback_type": "helpful",
            "comments": "関連性の高い求人でした"
        }

        response = await client.post(
            f"/api/v1/recommendations/{job_id}/feedback",
            json=feedback_data,
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["message"] == "Feedback recorded successfully"

    async def test_recommendation_explanation(self, client, authenticated_user_token, test_jobs_with_variety):
        """推薦理由説明テスト"""
        job_id = test_jobs_with_variety[0].job_id

        response = await client.get(
            f"/api/v1/recommendations/{job_id}/explanation",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "explanation" in data
        assert "factors" in data
        assert "score_breakdown" in data

        # 説明要素が含まれていることを確認
        assert len(data["factors"]) > 0
        for factor in data["factors"]:
            assert "factor_name" in factor
            assert "weight" in factor
            assert "description" in factor