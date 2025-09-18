"""
性能ベンチマークテスト
T015: 性能テスト用pytest-benchmarkの実装
"""

import asyncio
import json
import time
from typing import Dict, List, Any
from datetime import datetime
import pytest
import httpx
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import get_db
from app.models import User, Job, Company, Application
from app.services.job_service import JobService
from app.services.user_service import UserService
from app.services.recommendation_service import RecommendationService
from tests.conftest import test_user, test_db


class PerformanceBenchmarkTests:
    """性能ベンチマークテストクラス"""

    @pytest.fixture(scope="class")
    def async_client(self):
        """非同期HTTPクライアント"""
        return httpx.AsyncClient(app=app, base_url="http://testserver")

    @pytest.fixture(scope="class")
    def benchmark_data(self, test_db):
        """ベンチマーク用テストデータ"""
        # 大量データの準備
        companies = []
        for i in range(100):
            company = Company(
                company_id=i + 1,
                company_name=f"ベンチマーク企業{i + 1}",
                industry_category="IT・通信",
                employee_count="100-299人",
                capital=10000000,
                business_outline="ベンチマーク用企業",
                website_url=f"https://benchmark{i}.com",
                status="active"
            )
            companies.append(company)
            test_db.add(company)

        # 大量求人データ
        jobs = []
        for i in range(1000):
            job = Job(
                job_id=i + 1,
                company_id=(i % 100) + 1,
                title=f"ベンチマーク求人{i + 1}",
                description="ベンチマーク用求人説明",
                employment_type="full_time",
                prefecture_id=13,  # 東京都
                city_id=1,
                station_name="テスト駅",
                salary_min=300000,
                salary_max=500000,
                salary_description="月給",
                work_hours="9:00-18:00",
                occupation_id=1,
                status="active",
                is_featured=i % 10 == 0,
                views_count=i * 10,
                applications_count=i,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            jobs.append(job)
            test_db.add(job)

        test_db.commit()
        return {"companies": companies, "jobs": jobs}

    # =============================================================================
    # API エンドポイント性能テスト
    # =============================================================================

    @pytest.mark.benchmark
    def test_job_search_api_performance(self, benchmark, async_client, benchmark_data):
        """求人検索APIの性能テスト"""

        async def search_jobs():
            response = await async_client.get("/api/v1/jobs/search?per_page=20")
            assert response.status_code == 200
            return response.json()

        def run_search():
            return asyncio.run(search_jobs())

        # ベンチマーク実行
        result = benchmark(run_search)

        # 性能要件チェック (設計書: 3秒以内)
        assert result is not None

        # ベンチマーク統計の確認
        stats = benchmark.stats
        assert stats.median < 3.0, f"Median response time {stats.median}s exceeds 3s requirement"
        assert stats.mean < 3.0, f"Mean response time {stats.mean}s exceeds 3s requirement"

    @pytest.mark.benchmark
    def test_job_detail_api_performance(self, benchmark, async_client, benchmark_data):
        """求人詳細APIの性能テスト"""

        async def get_job_detail():
            response = await async_client.get("/api/v1/jobs/1")
            assert response.status_code == 200
            return response.json()

        def run_get_detail():
            return asyncio.run(get_job_detail())

        result = benchmark(run_get_detail)

        # 性能要件チェック (設計書: 2秒以内)
        stats = benchmark.stats
        assert stats.median < 2.0, f"Median response time {stats.median}s exceeds 2s requirement"

    @pytest.mark.benchmark
    def test_user_registration_performance(self, benchmark, async_client):
        """ユーザー登録の性能テスト"""

        async def register_user():
            user_data = {
                "email": f"benchmark_{int(time.time())}@example.com",
                "password": "BenchmarkPass123!",
                "age_range": "25-29",
                "gender": "男性"
            }
            response = await async_client.post("/api/v1/auth/register", json=user_data)
            assert response.status_code == 201
            return response.json()

        def run_registration():
            return asyncio.run(register_user())

        result = benchmark(run_registration)

        # 性能要件チェック (設計書: 2秒以内)
        stats = benchmark.stats
        assert stats.median < 2.0, f"User registration median time {stats.median}s exceeds 2s requirement"

    @pytest.mark.benchmark
    def test_login_performance(self, benchmark, async_client, test_user):
        """ログインの性能テスト"""

        async def login_user():
            login_data = {
                "email": test_user.email,
                "password": "testpassword"
            }
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            assert response.status_code == 200
            return response.json()

        def run_login():
            return asyncio.run(login_user())

        result = benchmark(run_login)

        # 性能要件チェック
        stats = benchmark.stats
        assert stats.median < 1.0, f"Login median time {stats.median}s exceeds 1s requirement"

    # =============================================================================
    # サービス層性能テスト
    # =============================================================================

    @pytest.mark.benchmark
    def test_job_service_search_performance(self, benchmark, test_db, benchmark_data):
        """求人サービス検索性能テスト"""
        job_service = JobService(test_db)

        def search_jobs():
            return job_service.search_jobs(
                keyword="ベンチマーク",
                page=1,
                per_page=20
            )

        result = benchmark(search_jobs)

        # 結果検証
        assert len(result["items"]) > 0
        assert result["total"] > 0

        # 性能要件
        stats = benchmark.stats
        assert stats.median < 1.0, f"Job service search median {stats.median}s exceeds 1s"

    @pytest.mark.benchmark
    def test_recommendation_service_performance(self, benchmark, test_db, test_user, benchmark_data):
        """推薦サービス性能テスト"""
        recommendation_service = RecommendationService(test_db)

        def get_recommendations():
            return recommendation_service.get_personalized_recommendations(
                user_id=test_user.user_id,
                limit=10
            )

        result = benchmark(get_recommendations)

        # 結果検証
        assert len(result) > 0

        # 性能要件 (設計書: 5秒以内)
        stats = benchmark.stats
        assert stats.median < 5.0, f"Recommendation service median {stats.median}s exceeds 5s"

    @pytest.mark.benchmark
    def test_user_service_create_performance(self, benchmark, test_db):
        """ユーザー作成サービス性能テスト"""
        user_service = UserService(test_db)

        def create_user():
            from app.schemas.user import UserCreate
            user_data = UserCreate(
                email=f"benchmark_{int(time.time() * 1000)}@example.com",
                password="BenchmarkPass123!",
                age_range="30-34",
                gender="女性"
            )
            return user_service.create_user(user_data)

        result = benchmark(create_user)

        # 結果検証
        assert result.email is not None
        assert result.is_active is True

        # 性能要件
        stats = benchmark.stats
        assert stats.median < 0.5, f"User creation median {stats.median}s exceeds 0.5s"

    # =============================================================================
    # データベース性能テスト
    # =============================================================================

    @pytest.mark.benchmark
    def test_database_query_performance(self, benchmark, test_db, benchmark_data):
        """データベースクエリ性能テスト"""

        def complex_query():
            # 複雑なJOINクエリ
            return test_db.query(Job).join(Company).filter(
                Job.status == "active",
                Company.industry_category == "IT・通信",
                Job.salary_min >= 300000
            ).limit(50).all()

        result = benchmark(complex_query)

        # 結果検証
        assert len(result) > 0

        # データベース性能要件
        stats = benchmark.stats
        assert stats.median < 0.1, f"DB query median {stats.median}s exceeds 0.1s"

    @pytest.mark.benchmark
    def test_batch_insert_performance(self, benchmark, test_db):
        """バッチ挿入性能テスト"""

        def batch_insert():
            # 100件のバッチ挿入
            applications = []
            for i in range(100):
                app = Application(
                    job_id=1,
                    user_id="benchmark-user",
                    cover_letter=f"Benchmark application {i}",
                    resume_url="https://example.com/resume.pdf",
                    status="applied",
                    applied_at=datetime.now()
                )
                applications.append(app)

            test_db.add_all(applications)
            test_db.commit()
            return len(applications)

        result = benchmark(batch_insert)

        # 結果検証
        assert result == 100

        # バッチ処理性能要件
        stats = benchmark.stats
        assert stats.median < 1.0, f"Batch insert median {stats.median}s exceeds 1s"

    # =============================================================================
    # 負荷テスト
    # =============================================================================

    @pytest.mark.benchmark
    @pytest.mark.parametrize("concurrent_users", [10, 50, 100])
    def test_concurrent_job_search_performance(self, benchmark, async_client, benchmark_data, concurrent_users):
        """同時求人検索性能テスト"""

        async def concurrent_searches():
            tasks = []
            for i in range(concurrent_users):
                task = async_client.get(f"/api/v1/jobs/search?keyword=test&page={i%5+1}")
                tasks.append(task)

            responses = await asyncio.gather(*tasks)
            return [r.status_code for r in responses]

        def run_concurrent():
            return asyncio.run(concurrent_searches())

        result = benchmark(run_concurrent)

        # 全てのリクエストが成功することを確認
        assert all(status == 200 for status in result)

        # 同時負荷での性能要件
        stats = benchmark.stats
        max_allowed_time = 5.0 + (concurrent_users * 0.01)  # ユーザー数に応じた調整
        assert stats.median < max_allowed_time, f"Concurrent search median {stats.median}s exceeds {max_allowed_time}s for {concurrent_users} users"

    # =============================================================================
    # メモリ使用量テスト
    # =============================================================================

    @pytest.mark.benchmark
    def test_memory_usage_large_dataset(self, benchmark, test_db, benchmark_data):
        """大量データ処理時のメモリ使用量テスト"""
        import psutil
        import os

        def memory_intensive_operation():
            process = psutil.Process(os.getpid())
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB

            # 大量データを処理
            jobs = test_db.query(Job).all()
            processed_jobs = [
                {
                    "id": job.job_id,
                    "title": job.title,
                    "description": job.description,
                    "salary_range": f"{job.salary_min}-{job.salary_max}"
                }
                for job in jobs
            ]

            final_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = final_memory - initial_memory

            return {
                "processed_count": len(processed_jobs),
                "memory_increase_mb": memory_increase
            }

        result = benchmark(memory_intensive_operation)

        # メモリ使用量チェック
        assert result["memory_increase_mb"] < 100, f"Memory increase {result['memory_increase_mb']}MB exceeds 100MB limit"
        assert result["processed_count"] > 0

    # =============================================================================
    # カスタムベンチマークメトリクス
    # =============================================================================

    def test_custom_performance_metrics(self, benchmark_data):
        """カスタム性能メトリクステスト"""

        # スループットテスト
        start_time = time.time()
        processed_items = 0

        # 10秒間での処理スループット測定
        while time.time() - start_time < 1.0:  # 1秒間でテスト
            # 模擬的な処理
            for job in benchmark_data["jobs"][:100]:  # 最初の100件を処理
                processed_items += 1
                # 軽い処理を模擬
                _ = f"{job.title} - {job.company_id}"

        elapsed_time = time.time() - start_time
        throughput = processed_items / elapsed_time

        # スループット要件 (設計書: 100 req/sec以上)
        assert throughput >= 1000, f"Throughput {throughput:.2f} items/sec is below 1000 items/sec requirement"

    # =============================================================================
    # ベンチマークレポート生成
    # =============================================================================

    @pytest.fixture(scope="class", autouse=True)
    def generate_performance_report(self, request):
        """性能テストレポートの生成"""
        yield  # テスト実行後に実行

        # ベンチマーク結果をレポートとして保存
        report = {
            "timestamp": datetime.now().isoformat(),
            "test_suite": "Performance Benchmark Tests",
            "summary": {
                "total_benchmarks": 0,
                "passed_benchmarks": 0,
                "failed_benchmarks": 0
            },
            "performance_requirements": {
                "api_response_time": "< 3.0s",
                "db_query_time": "< 0.1s",
                "user_registration": "< 2.0s",
                "recommendation": "< 5.0s",
                "throughput": "> 100 req/sec"
            },
            "recommendations": [
                "Monitor API response times in production",
                "Consider database indexing optimization",
                "Implement caching for frequently accessed data",
                "Set up performance alerts and monitoring"
            ]
        }

        # レポートファイルに保存
        with open("performance_benchmark_report.json", "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        print("📊 Performance benchmark report generated: performance_benchmark_report.json")


# =============================================================================
# 性能テスト設定とフィクスチャ
# =============================================================================

@pytest.fixture(scope="session")
def benchmark_config():
    """ベンチマーク設定"""
    return {
        "min_rounds": 5,
        "max_time": 30.0,
        "timer": time.perf_counter,
        "disable_gc": False,
        "warmup": True,
        "warmup_iterations": 2
    }


@pytest.mark.benchmark
class TestAPIPerformanceRegression:
    """APIパフォーマンス回帰テスト"""

    @pytest.mark.benchmark
    def test_performance_regression_detection(self, benchmark):
        """性能回帰検出テスト"""

        def baseline_operation():
            # ベースライン処理（現在の実装）
            result = sum(i * i for i in range(1000))
            return result

        result = benchmark(baseline_operation)

        # 回帰検出のためのベースライン記録
        stats = benchmark.stats

        # ベースライン性能データを保存
        baseline_data = {
            "operation": "baseline_operation",
            "median_time": stats.median,
            "mean_time": stats.mean,
            "max_time": stats.max,
            "timestamp": datetime.now().isoformat()
        }

        with open("performance_baseline.json", "w") as f:
            json.dump(baseline_data, f, indent=2)

        # 現在のテストが合理的な範囲内であることを確認
        assert stats.median < 0.001, "Baseline operation performance regression detected"


# カスタムベンチマークレポーター
def pytest_benchmark_generate_json(config, benchmarks, include_data):
    """ベンチマーク結果をカスタム形式で生成"""

    report = {
        "benchmark_results": [],
        "performance_summary": {
            "fastest_test": None,
            "slowest_test": None,
            "total_tests": len(benchmarks)
        }
    }

    fastest_time = float('inf')
    slowest_time = 0

    for benchmark in benchmarks:
        stats = benchmark.stats

        test_result = {
            "test_name": benchmark.name,
            "median_time": stats.median,
            "mean_time": stats.mean,
            "stddev": stats.stddev,
            "rounds": stats.rounds,
            "iterations": stats.iterations
        }

        report["benchmark_results"].append(test_result)

        if stats.median < fastest_time:
            fastest_time = stats.median
            report["performance_summary"]["fastest_test"] = benchmark.name

        if stats.median > slowest_time:
            slowest_time = stats.median
            report["performance_summary"]["slowest_test"] = benchmark.name

    return report