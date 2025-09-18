import pytest
import json
from httpx import AsyncClient
from app.main import app
from app.core.security import create_access_token
from app.models import Job, Company, Occupation, Prefecture, City, JobFeature
from app.models.enums import EmploymentType, Gender, AgeRange, Status
from datetime import datetime, timedelta


@pytest.mark.asyncio
class TestJobSearchAPI:
    """求人検索API統合テスト"""

    @pytest.fixture
    async def client(self):
        async with AsyncClient(app=app, base_url="http://testserver") as ac:
            yield ac

    @pytest.fixture
    async def authenticated_user_token(self, client, test_user):
        token = create_access_token(subject=str(test_user.user_id))
        return token

    @pytest.fixture
    async def test_jobs(self, db):
        """テスト用求人データ"""
        company = Company(
            company_id=1,
            company_name="テスト株式会社",
            industry_category="IT・通信",
            employee_count="100-299人",
            capital=10000000,
            business_outline="ソフトウェア開発",
            website_url="https://test-company.com",
            status=Status.ACTIVE,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(company)

        prefecture = db.query(Prefecture).first()
        city = db.query(City).filter_by(prefecture_id=prefecture.prefecture_id).first()
        occupation = db.query(Occupation).first()

        jobs = []
        for i in range(5):
            job = Job(
                job_id=i + 1,
                company_id=company.company_id,
                title=f"テスト求人{i + 1}",
                description=f"テスト求人{i + 1}の詳細説明",
                employment_type=EmploymentType.FULL_TIME if i % 2 == 0 else EmploymentType.PART_TIME,
                prefecture_id=prefecture.prefecture_id,
                city_id=city.city_id,
                station_name="テスト駅",
                salary_min=1000 + (i * 100),
                salary_max=1500 + (i * 100),
                salary_description="月給",
                work_hours="9:00-18:00",
                break_time="12:00-13:00",
                vacation_days="土日祝",
                benefits="社会保険完備",
                qualification_required="不問",
                qualification_preferred="要相談",
                application_method="Web応募",
                selection_process="書類選考→面接",
                contact_info="hr@test-company.com",
                occupation_id=occupation.occupation_id,
                status=Status.ACTIVE,
                is_featured=i == 0,
                views_count=i * 10,
                applications_count=i * 2,
                created_at=datetime.now() - timedelta(days=i),
                updated_at=datetime.now() - timedelta(days=i),
                expires_at=datetime.now() + timedelta(days=30)
            )
            jobs.append(job)
            db.add(job)

        db.commit()
        return jobs

    async def test_search_jobs_basic(self, client, test_jobs):
        """基本的な求人検索テスト"""
        response = await client.get("/api/v1/jobs/search")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "per_page" in data
        assert len(data["items"]) > 0
        assert data["total"] == 5

    async def test_search_jobs_with_keyword(self, client, test_jobs):
        """キーワード検索テスト"""
        response = await client.get("/api/v1/jobs/search", params={"keyword": "テスト求人1"})

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert "テスト求人1" in data["items"][0]["title"]

    async def test_search_jobs_with_location(self, client, test_jobs):
        """地域検索テスト"""
        prefecture = Prefecture.query.first()
        city = City.query.filter_by(prefecture_id=prefecture.prefecture_id).first()

        response = await client.get(
            "/api/v1/jobs/search",
            params={
                "prefecture_id": prefecture.prefecture_id,
                "city_id": city.city_id
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 5
        for job in data["items"]:
            assert job["prefecture_id"] == prefecture.prefecture_id
            assert job["city_id"] == city.city_id

    async def test_search_jobs_with_employment_type(self, client, test_jobs):
        """雇用形態絞り込みテスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={"employment_type": EmploymentType.FULL_TIME.value}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        for job in data["items"]:
            assert job["employment_type"] == EmploymentType.FULL_TIME.value

    async def test_search_jobs_with_salary_range(self, client, test_jobs):
        """給与範囲検索テスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={
                "salary_min": 1200,
                "salary_max": 1400
            }
        )

        assert response.status_code == 200
        data = response.json()
        for job in data["items"]:
            assert job["salary_min"] >= 1200 or job["salary_max"] <= 1400

    async def test_search_jobs_with_pagination(self, client, test_jobs):
        """ページネーションテスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={"page": 1, "per_page": 2}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert data["total"] == 5
        assert data["pages"] == 3

    async def test_search_jobs_with_sorting(self, client, test_jobs):
        """ソート機能テスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={"sort": "created_at", "order": "desc"}
        )

        assert response.status_code == 200
        data = response.json()

        # 作成日時の降順でソートされていることを確認
        for i in range(len(data["items"]) - 1):
            current = datetime.fromisoformat(data["items"][i]["created_at"].replace("Z", "+00:00"))
            next_item = datetime.fromisoformat(data["items"][i + 1]["created_at"].replace("Z", "+00:00"))
            assert current >= next_item

    async def test_search_jobs_with_features(self, client, db, test_jobs):
        """特徴検索テスト"""
        # テスト用の特徴を追加
        feature = JobFeature(
            job_id=test_jobs[0].job_id,
            feature_name="駅近",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        db.add(feature)
        db.commit()

        response = await client.get(
            "/api/v1/jobs/search",
            params={"features": ["駅近"]}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) >= 1

        # 結果に駅近の特徴が含まれることを確認
        found_feature = False
        for job in data["items"]:
            if "features" in job:
                for feature in job["features"]:
                    if feature["feature_name"] == "駅近":
                        found_feature = True
                        break
        assert found_feature

    async def test_search_jobs_complex_query(self, client, test_jobs):
        """複合検索テスト"""
        prefecture = Prefecture.query.first()

        response = await client.get(
            "/api/v1/jobs/search",
            params={
                "keyword": "テスト",
                "prefecture_id": prefecture.prefecture_id,
                "employment_type": EmploymentType.FULL_TIME.value,
                "salary_min": 1000,
                "sort": "salary_min",
                "order": "desc",
                "page": 1,
                "per_page": 3
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) <= 3

        # 各条件を満たしているか確認
        for job in data["items"]:
            assert "テスト" in job["title"]
            assert job["prefecture_id"] == prefecture.prefecture_id
            assert job["employment_type"] == EmploymentType.FULL_TIME.value
            assert job["salary_min"] >= 1000

    async def test_search_jobs_no_results(self, client, test_jobs):
        """検索結果なしテスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={"keyword": "存在しない求人"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 0
        assert data["total"] == 0

    async def test_search_jobs_invalid_parameters(self, client, test_jobs):
        """無効なパラメータテスト"""
        response = await client.get(
            "/api/v1/jobs/search",
            params={"page": -1, "per_page": 1001}
        )

        assert response.status_code == 422
        error_data = response.json()
        assert "detail" in error_data

    async def test_get_job_detail(self, client, test_jobs):
        """求人詳細取得テスト"""
        job_id = test_jobs[0].job_id

        response = await client.get(f"/api/v1/jobs/{job_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["job_id"] == job_id
        assert data["title"] == test_jobs[0].title
        assert data["description"] == test_jobs[0].description
        assert "company" in data
        assert "occupation" in data

    async def test_get_job_detail_not_found(self, client):
        """存在しない求人詳細取得テスト"""
        response = await client.get("/api/v1/jobs/99999")

        assert response.status_code == 404
        error_data = response.json()
        assert error_data["detail"] == "Job not found"

    async def test_get_featured_jobs(self, client, test_jobs):
        """おすすめ求人取得テスト"""
        response = await client.get("/api/v1/jobs/featured")

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

        # 全ておすすめ求人であることを確認
        for job in data:
            assert job["is_featured"] is True

    async def test_get_recent_jobs(self, client, test_jobs):
        """新着求人取得テスト"""
        response = await client.get("/api/v1/jobs/recent", params={"limit": 3})

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

        # 作成日時の降順でソートされていることを確認
        for i in range(len(data) - 1):
            current = datetime.fromisoformat(data[i]["created_at"].replace("Z", "+00:00"))
            next_item = datetime.fromisoformat(data[i + 1]["created_at"].replace("Z", "+00:00"))
            assert current >= next_item

    async def test_increment_job_views(self, client, authenticated_user_token, test_jobs):
        """求人閲覧数増加テスト"""
        job_id = test_jobs[0].job_id
        initial_views = test_jobs[0].views_count

        response = await client.post(
            f"/api/v1/jobs/{job_id}/view",
            headers={"Authorization": f"Bearer {authenticated_user_token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "View recorded successfully"

        # 閲覧数が増加していることを確認
        response = await client.get(f"/api/v1/jobs/{job_id}")
        job_data = response.json()
        assert job_data["views_count"] == initial_views + 1

    async def test_job_search_filters(self, client, test_jobs):
        """検索フィルター組み合わせテスト"""
        # 複数の検索条件を組み合わせたテスト
        test_cases = [
            {"employment_type": EmploymentType.FULL_TIME.value, "salary_min": 1000},
            {"keyword": "テスト", "sort": "salary_max", "order": "desc"},
            {"page": 2, "per_page": 2},
        ]

        for params in test_cases:
            response = await client.get("/api/v1/jobs/search", params=params)
            assert response.status_code == 200
            data = response.json()
            assert "items" in data
            assert "total" in data

    async def test_search_jobs_performance(self, client, test_jobs):
        """検索パフォーマンステスト"""
        import time

        start_time = time.time()
        response = await client.get("/api/v1/jobs/search", params={"per_page": 50})
        end_time = time.time()

        assert response.status_code == 200
        response_time = end_time - start_time

        # 2秒以内で応答することを確認
        assert response_time < 2.0, f"Response time {response_time} seconds exceeds 2.0 seconds"

    async def test_search_jobs_cache_headers(self, client, test_jobs):
        """検索結果キャッシュヘッダーテスト"""
        response = await client.get("/api/v1/jobs/search")

        assert response.status_code == 200
        # キャッシュ関連のヘッダーが適切に設定されていることを確認
        assert "cache-control" in response.headers
        assert response.headers["cache-control"] in ["public, max-age=300", "no-cache"]

    async def test_search_jobs_sql_injection(self, client, test_jobs):
        """SQLインジェクション対策テスト"""
        malicious_params = [
            {"keyword": "'; DROP TABLE jobs; --"},
            {"keyword": "' OR 1=1 --"},
            {"sort": "'; DROP TABLE jobs; --"},
        ]

        for params in malicious_params:
            response = await client.get("/api/v1/jobs/search", params=params)
            # エラーになるか、正常に処理されるが何も削除されない
            assert response.status_code in [200, 400, 422]

            # テストデータが削除されていないことを確認
            check_response = await client.get("/api/v1/jobs/search")
            assert check_response.status_code == 200
            assert len(check_response.json()["items"]) > 0

    async def test_search_jobs_xss_prevention(self, client, test_jobs):
        """XSS対策テスト"""
        malicious_script = "<script>alert('xss')</script>"

        response = await client.get(
            "/api/v1/jobs/search",
            params={"keyword": malicious_script}
        )

        assert response.status_code == 200
        data = response.json()

        # レスポンスに生のスクリプトが含まれていないことを確認
        response_text = json.dumps(data)
        assert malicious_script not in response_text
        assert "&lt;script&gt;" not in response_text  # エスケープもチェック