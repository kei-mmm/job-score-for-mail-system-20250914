"""
Allure拡張テストスイート
既存テストにAllureレポート機能を追加
"""

import allure
import json
import time
from typing import Dict, Any
import pytest
import httpx
from sqlalchemy.orm import Session

from tests.allure_config import (
    allure_test_case, allure_api_test, AllureReportUtils, AllureTestReporter
)
from app.main import app
from app.models import User, Job, Company
from tests.conftest import test_user, test_db


@allure.feature("User Management")
@allure.story("User Registration")
class TestUserRegistrationWithAllure:
    """ユーザー登録テスト（Allure拡張）"""

    @allure_test_case(
        feature="User Management",
        story="User Registration",
        severity="critical",
        title="Valid User Registration",
        description="Test successful user registration with valid data"
    )
    @allure.tag("user", "registration", "positive")
    def test_valid_user_registration(self, test_db):
        """正常なユーザー登録テスト"""

        with AllureReportUtils.add_test_step("Prepare test data"):
            user_data = {
                "email": "allure_test@example.com",
                "password": "AllureTest123!",
                "age_range": "25-29",
                "gender": "男性"
            }
            AllureReportUtils.add_test_data({"input_data": user_data})

        with AllureReportUtils.add_test_step("Execute user registration"):
            from app.services.user_service import UserService
            user_service = UserService(test_db)

            from app.schemas.user import UserCreate
            user_create = UserCreate(**user_data)

            user = user_service.create_user(user_create)

        with AllureReportUtils.add_test_step("Verify registration result"):
            assert user.email == user_data["email"]
            assert user.is_active is True
            assert user.age_range == user_data["age_range"]

            AllureReportUtils.add_test_data({
                "result": {
                    "user_id": user.user_id,
                    "email": user.email,
                    "is_active": user.is_active,
                    "created_at": user.created_at.isoformat()
                }
            })

    @allure_test_case(
        feature="User Management",
        story="User Registration",
        severity="normal",
        title="Duplicate Email Registration",
        description="Test registration failure with duplicate email"
    )
    @allure.tag("user", "registration", "negative")
    def test_duplicate_email_registration(self, test_db, test_user):
        """重複メール登録テスト"""

        with AllureReportUtils.add_test_step("Prepare duplicate email data"):
            duplicate_data = {
                "email": test_user.email,  # 既存ユーザーのメール
                "password": "DuplicateTest123!",
                "age_range": "30-34",
                "gender": "女性"
            }
            AllureReportUtils.add_test_data({"duplicate_attempt": duplicate_data})

        with AllureReportUtils.add_test_step("Attempt registration with duplicate email"):
            from app.services.user_service import UserService
            from app.schemas.user import UserCreate
            from app.core.exceptions import ValidationError

            user_service = UserService(test_db)
            user_create = UserCreate(**duplicate_data)

            with pytest.raises(ValidationError) as exc_info:
                user_service.create_user(user_create)

        with AllureReportUtils.add_test_step("Verify error response"):
            assert "already registered" in str(exc_info.value)
            AllureReportUtils.add_test_data({
                "expected_error": "Email already registered",
                "actual_error": str(exc_info.value)
            })


@allure.feature("Authentication")
@allure.story("Login Process")
class TestLoginWithAllure:
    """ログインテスト（Allure拡張）"""

    @allure_api_test("/api/v1/auth/login", "POST")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("Successful Login")
    def test_successful_login(self, test_user):
        """成功ログインテスト"""

        with AllureReportUtils.add_test_step("Prepare login credentials"):
            login_data = {
                "email": test_user.email,
                "password": "testpassword"
            }

        with AllureReportUtils.add_test_step("Send login request") as step:
            async def login():
                async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
                    response = await client.post("/api/v1/auth/login", json=login_data)
                    return response

            import asyncio
            response = asyncio.run(login())

            # API リクエスト・レスポンスをAllureに添付
            AllureReportUtils.add_api_request_response(
                request_data={"endpoint": "/api/v1/auth/login", "method": "POST", "data": login_data},
                response_data={"status_code": response.status_code, "response": response.json()}
            )

        with AllureReportUtils.add_test_step("Verify login response"):
            assert response.status_code == 200
            response_data = response.json()
            assert "access_token" in response_data
            assert "token_type" in response_data

            AllureReportUtils.add_test_data({
                "login_success": True,
                "token_type": response_data["token_type"],
                "expires_in": response_data.get("expires_in")
            })


@allure.feature("Job Management")
@allure.story("Job Search")
class TestJobSearchWithAllure:
    """求人検索テスト（Allure拡張）"""

    @allure_api_test("/api/v1/jobs/search", "GET")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("Basic Job Search")
    @allure.description("Test basic job search functionality with pagination")
    def test_basic_job_search(self, test_db):
        """基本求人検索テスト"""

        with AllureReportUtils.add_test_step("Setup test jobs"):
            # テスト用求人データを作成
            self._create_test_jobs(test_db, count=5)
            AllureReportUtils.add_test_data({"test_jobs_created": 5})

        with AllureReportUtils.add_test_step("Execute job search"):
            async def search():
                async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
                    response = await client.get("/api/v1/jobs/search?per_page=3")
                    return response

            import asyncio
            response = asyncio.run(search())

            AllureReportUtils.add_api_request_response(
                request_data={"endpoint": "/api/v1/jobs/search", "params": {"per_page": 3}},
                response_data={"status_code": response.status_code, "response": response.json()}
            )

        with AllureReportUtils.add_test_step("Verify search results"):
            assert response.status_code == 200
            data = response.json()

            assert "items" in data
            assert "total" in data
            assert "page" in data
            assert len(data["items"]) <= 3

            # 検索結果の詳細をAllureに記録
            search_metrics = {
                "total_jobs": data["total"],
                "returned_jobs": len(data["items"]),
                "current_page": data["page"],
                "per_page": data.get("per_page", 20)
            }
            AllureReportUtils.add_test_data({"search_metrics": search_metrics})

    @allure_test_case(
        feature="Job Management",
        story="Job Search",
        severity="normal",
        title="Job Search with Filters",
        description="Test job search with various filters applied"
    )
    @allure.tag("job", "search", "filter")
    def test_job_search_with_filters(self, test_db):
        """フィルター付き求人検索テスト"""

        with AllureReportUtils.add_test_step("Setup filtered test data"):
            self._create_test_jobs(test_db, count=10)
            filters = {
                "keyword": "エンジニア",
                "employment_type": "full_time",
                "salary_min": "3000000"
            }
            AllureReportUtils.add_test_data({"applied_filters": filters})

        with AllureReportUtils.add_test_step("Execute filtered search"):
            async def filtered_search():
                async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
                    params = "&".join(f"{k}={v}" for k, v in filters.items())
                    response = await client.get(f"/api/v1/jobs/search?{params}")
                    return response

            import asyncio
            response = asyncio.run(filtered_search())

        with AllureReportUtils.add_test_step("Analyze filter effectiveness"):
            assert response.status_code == 200
            data = response.json()

            # フィルター結果の分析
            filter_analysis = {
                "total_matches": data["total"],
                "filter_effectiveness": data["total"] / 10 * 100,  # 10件中の一致率
                "jobs_returned": len(data["items"])
            }

            AllureReportUtils.add_test_data({"filter_analysis": filter_analysis})

            # フィルターが適切に動作していることを確認
            for job in data["items"]:
                if filters.get("employment_type"):
                    assert job["employment_type"] == filters["employment_type"]

    def _create_test_jobs(self, db: Session, count: int = 5):
        """テスト用求人作成ヘルパー"""
        # 会社作成
        company = Company(
            company_id=999,
            company_name="Allureテスト会社",
            industry_category="IT・通信",
            employee_count="100-299人",
            capital=50000000,
            business_outline="テスト用会社",
            website_url="https://allure-test.com",
            status="active"
        )
        db.merge(company)  # merge to handle existing

        # 求人作成
        for i in range(count):
            job = Job(
                job_id=1000 + i,
                company_id=999,
                title=f"Allureテスト求人{i + 1}",
                description="Allure用テスト求人",
                employment_type="full_time",
                prefecture_id=13,  # 東京都
                city_id=1,
                station_name="テスト駅",
                salary_min=3000000 + (i * 100000),
                salary_max=5000000 + (i * 100000),
                salary_description="月給",
                occupation_id=1,
                status="active",
                is_featured=i == 0
            )
            db.merge(job)

        db.commit()


@allure.feature("Performance Testing")
@allure.story("Response Time Measurement")
class TestPerformanceWithAllure:
    """性能テスト（Allure拡張）"""

    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("API Response Time Performance")
    @allure.description("Measure and verify API response times meet requirements")
    @allure.tag("performance", "api", "response-time")
    def test_api_response_time_with_allure(self, test_db):
        """API応答時間テスト"""

        with AllureReportUtils.add_test_step("Setup performance test environment"):
            self._create_test_jobs(test_db, count=100)
            performance_requirements = {
                "max_response_time": 3.0,
                "acceptable_response_time": 2.0,
                "target_response_time": 1.0
            }
            AllureReportUtils.add_test_data({"performance_requirements": performance_requirements})

        with AllureReportUtils.add_test_step("Execute performance measurements"):
            response_times = []

            for i in range(5):  # 5回測定
                start_time = time.time()

                async def api_call():
                    async with httpx.AsyncClient(app=app, base_url="http://testserver") as client:
                        response = await client.get("/api/v1/jobs/search?per_page=20")
                        return response

                import asyncio
                response = asyncio.run(api_call())

                end_time = time.time()
                response_time = end_time - start_time
                response_times.append(response_time)

                assert response.status_code == 200

        with AllureReportUtils.add_test_step("Analyze performance results"):
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            min_response_time = min(response_times)

            performance_results = {
                "measurements": response_times,
                "average_time": avg_response_time,
                "max_time": max_response_time,
                "min_time": min_response_time,
                "requirement_met": max_response_time < performance_requirements["max_response_time"],
                "target_met": avg_response_time < performance_requirements["target_response_time"]
            }

            AllureReportUtils.add_test_data({"performance_results": performance_results})

            # 性能要件の確認
            assert max_response_time < performance_requirements["max_response_time"], \
                f"Max response time {max_response_time}s exceeds requirement {performance_requirements['max_response_time']}s"

            # パフォーマンス警告
            if avg_response_time > performance_requirements["acceptable_response_time"]:
                allure.attach(
                    f"Warning: Average response time {avg_response_time:.3f}s exceeds acceptable threshold {performance_requirements['acceptable_response_time']}s",
                    name="Performance Warning",
                    attachment_type=allure.attachment_type.TEXT
                )

    def _create_test_jobs(self, db: Session, count: int = 5):
        """テスト用求人作成（再利用）"""
        # 前のメソッドと同じ実装
        company = Company(
            company_id=999,
            company_name="パフォーマンステスト会社",
            industry_category="IT・通信",
            employee_count="100-299人",
            capital=50000000,
            business_outline="パフォーマンステスト用",
            website_url="https://performance-test.com",
            status="active"
        )
        db.merge(company)

        for i in range(count):
            job = Job(
                job_id=2000 + i,
                company_id=999,
                title=f"パフォーマンステスト求人{i + 1}",
                description="パフォーマンス測定用求人",
                employment_type="full_time",
                prefecture_id=13,
                city_id=1,
                station_name="テスト駅",
                salary_min=3000000,
                salary_max=5000000,
                salary_description="月給",
                occupation_id=1,
                status="active",
                is_featured=False
            )
            db.merge(job)

        db.commit()


# テストスイート全体の設定
@allure.feature("Test Suite Management")
class TestSuiteReporting:
    """テストスイート全体の管理とレポート"""

    @pytest.fixture(scope="session", autouse=True)
    def test_session_setup(self):
        """テストセッション設定"""
        reporter = AllureTestReporter()

        session_info = {
            "test_suite": "Job Matching System - Enhanced Test Suite with Allure",
            "execution_environment": "CI/CD",
            "start_time": time.time()
        }

        reporter.start_test_session(session_info)

        yield reporter

        # セッション終了時
        end_time = time.time()
        session_info["end_time"] = end_time
        session_info["total_duration"] = end_time - session_info["start_time"]

        summary = reporter.generate_summary_report()
        allure.attach(
            json.dumps(session_info, indent=2),
            name="Test Session Summary",
            attachment_type=allure.attachment_type.JSON
        )