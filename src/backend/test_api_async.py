"""
FastAPI 非同期処理・データベース統合テスト
モックデータベースを使用した非同期APIテスト
"""

import pytest
import asyncio
from fastapi import FastAPI, HTTPException, Depends
from fastapi.testclient import TestClient
from typing import Dict, List, Optional, AsyncGenerator
from pydantic import BaseModel
from unittest.mock import AsyncMock, Mock
import json
from datetime import datetime


# テスト用非同期アプリケーション
app = FastAPI(title="非同期求人マッチングAPI", version="1.0.0")


# テスト用モデル
class JobCreate(BaseModel):
    application_name: str
    company_name: str
    salary: int
    employment_type_cd: int
    fee: float


class JobUpdate(BaseModel):
    application_name: Optional[str] = None
    company_name: Optional[str] = None
    salary: Optional[int] = None


class JobResponse(BaseModel):
    job_id: int
    application_name: str
    company_name: str
    salary: int
    employment_type_cd: int
    fee: float
    created_at: str
    score: Optional[float] = None


class BatchStatus(BaseModel):
    batch_id: str
    status: str
    progress: int
    started_at: str
    estimated_completion: Optional[str] = None


# モックデータベースサービス
class MockDatabaseService:
    def __init__(self):
        self.jobs = [
            {
                "job_id": 1,
                "application_name": "Python開発者",
                "company_name": "Tech Corp",
                "salary": 2500,
                "employment_type_cd": 1,
                "fee": 0.05,
                "created_at": "2024-01-01T10:00:00"
            },
            {
                "job_id": 2,
                "application_name": "React開発者",
                "company_name": "Frontend Inc",
                "salary": 2200,
                "employment_type_cd": 3,
                "fee": 0.04,
                "created_at": "2024-01-01T11:00:00"
            }
        ]
        self.next_job_id = 3

    async def get_jobs(self, limit: int = 10, offset: int = 0) -> List[Dict]:
        """求人一覧取得（非同期）"""
        await asyncio.sleep(0.01)  # DB接続シミュレーション
        return self.jobs[offset:offset + limit]

    async def get_job_by_id(self, job_id: int) -> Optional[Dict]:
        """個別求人取得（非同期）"""
        await asyncio.sleep(0.01)
        for job in self.jobs:
            if job["job_id"] == job_id:
                return job
        return None

    async def create_job(self, job_data: Dict) -> Dict:
        """求人作成（非同期）"""
        await asyncio.sleep(0.02)
        new_job = {
            "job_id": self.next_job_id,
            **job_data,
            "created_at": datetime.now().isoformat()
        }
        self.jobs.append(new_job)
        self.next_job_id += 1
        return new_job

    async def update_job(self, job_id: int, job_data: Dict) -> Optional[Dict]:
        """求人更新（非同期）"""
        await asyncio.sleep(0.02)
        for i, job in enumerate(self.jobs):
            if job["job_id"] == job_id:
                self.jobs[i].update(job_data)
                return self.jobs[i]
        return None

    async def delete_job(self, job_id: int) -> bool:
        """求人削除（非同期）"""
        await asyncio.sleep(0.01)
        for i, job in enumerate(self.jobs):
            if job["job_id"] == job_id:
                del self.jobs[i]
                return True
        return False


# モックスコア計算サービス
class MockScoringService:
    async def calculate_basic_score(self, job_data: Dict) -> float:
        """基礎スコア計算（非同期）"""
        await asyncio.sleep(0.05)  # 計算時間シミュレーション

        salary = job_data.get("salary", 1000)
        fee = job_data.get("fee", 0.1)

        salary_score = min(salary / 30, 100)
        fee_score = max(100 - fee * 1000, 10)

        return round(salary_score * 0.6 + fee_score * 0.4, 2)

    async def calculate_personalized_score(self, job_data: Dict, user_id: int) -> float:
        """パーソナライズスコア計算（非同期）"""
        await asyncio.sleep(0.1)  # より複雑な計算時間

        base_score = await self.calculate_basic_score(job_data)
        personalized_bonus = user_id % 10  # ユーザーIDベースのダミーボーナス

        return min(base_score + personalized_bonus, 100.0)


# モックバッチサービス
class MockBatchService:
    def __init__(self):
        self.batches = {}

    async def start_batch(self, batch_type: str) -> str:
        """バッチ処理開始（非同期）"""
        batch_id = f"batch_{len(self.batches) + 1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.batches[batch_id] = {
            "batch_id": batch_id,
            "status": "running",
            "progress": 0,
            "started_at": datetime.now().isoformat(),
            "batch_type": batch_type
        }

        return batch_id

    async def get_batch_status(self, batch_id: str) -> Optional[Dict]:
        """バッチステータス取得（非同期）"""
        await asyncio.sleep(0.01)
        batch = self.batches.get(batch_id)

        if batch:
            # 進捗シミュレーション
            if batch["status"] == "running":
                import random
                batch["progress"] = min(batch["progress"] + random.randint(5, 15), 100)
                if batch["progress"] >= 100:
                    batch["status"] = "completed"

        return batch


# 依存関係注入
db_service = MockDatabaseService()
scoring_service = MockScoringService()
batch_service = MockBatchService()


def get_db_service():
    return db_service


def get_scoring_service():
    return scoring_service


def get_batch_service():
    return batch_service


# 非同期エンドポイント
@app.get("/api/v1/jobs", response_model=List[JobResponse])
async def get_jobs(
    limit: int = 10,
    offset: int = 0,
    db: MockDatabaseService = Depends(get_db_service)
):
    """求人一覧取得（非同期）"""
    jobs = await db.get_jobs(limit, offset)
    return [JobResponse(**job) for job in jobs]


@app.get("/api/v1/jobs/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    include_score: bool = False,
    db: MockDatabaseService = Depends(get_db_service),
    scoring: MockScoringService = Depends(get_scoring_service)
):
    """個別求人取得（非同期）"""
    job = await db.get_job_by_id(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if include_score:
        job["score"] = await scoring.calculate_basic_score(job)

    return JobResponse(**job)


@app.post("/api/v1/jobs", response_model=JobResponse)
async def create_job(
    job_data: JobCreate,
    db: MockDatabaseService = Depends(get_db_service)
):
    """求人作成（非同期）"""
    job = await db.create_job(job_data.dict())
    return JobResponse(**job)


@app.put("/api/v1/jobs/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: int,
    job_data: JobUpdate,
    db: MockDatabaseService = Depends(get_db_service)
):
    """求人更新（非同期）"""
    # 空でないフィールドのみを更新
    update_data = {k: v for k, v in job_data.dict().items() if v is not None}

    job = await db.update_job(job_id, update_data)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse(**job)


@app.delete("/api/v1/jobs/{job_id}")
async def delete_job(
    job_id: int,
    db: MockDatabaseService = Depends(get_db_service)
):
    """求人削除（非同期）"""
    success = await db.delete_job(job_id)

    if not success:
        raise HTTPException(status_code=404, detail="Job not found")

    return {"message": f"Job {job_id} deleted successfully"}


@app.post("/api/v1/jobs/{job_id}/score")
async def calculate_job_score(
    job_id: int,
    user_id: Optional[int] = None,
    db: MockDatabaseService = Depends(get_db_service),
    scoring: MockScoringService = Depends(get_scoring_service)
):
    """求人スコア計算（非同期）"""
    job = await db.get_job_by_id(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if user_id:
        score = await scoring.calculate_personalized_score(job, user_id)
        score_type = "personalized"
    else:
        score = await scoring.calculate_basic_score(job)
        score_type = "basic"

    return {
        "job_id": job_id,
        "score": score,
        "score_type": score_type,
        "user_id": user_id
    }


@app.post("/api/v1/batches/start")
async def start_batch(
    batch_type: str = "daily_matching",
    batch_svc: MockBatchService = Depends(get_batch_service)
):
    """バッチ処理開始（非同期）"""
    batch_id = await batch_svc.start_batch(batch_type)

    return {
        "message": f"Batch {batch_type} started",
        "batch_id": batch_id
    }


@app.get("/api/v1/batches/{batch_id}/status", response_model=BatchStatus)
async def get_batch_status(
    batch_id: str,
    batch_svc: MockBatchService = Depends(get_batch_service)
):
    """バッチステータス取得（非同期）"""
    status = await batch_svc.get_batch_status(batch_id)

    if not status:
        raise HTTPException(status_code=404, detail="Batch not found")

    return BatchStatus(**status)


# テストクライアント
client = TestClient(app)


# 非同期APIテスト
def test_async_jobs_list():
    """非同期求人一覧取得テスト"""
    response = client.get("/api/v1/jobs")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["application_name"] == "Python開発者"


def test_async_job_detail():
    """非同期個別求人取得テスト"""
    response = client.get("/api/v1/jobs/1")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == 1
    assert data["application_name"] == "Python開発者"


def test_async_job_detail_with_score():
    """スコア込み求人取得テスト"""
    response = client.get("/api/v1/jobs/1?include_score=true")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == 1
    assert "score" in data
    assert data["score"] > 0


def test_async_job_create():
    """非同期求人作成テスト"""
    new_job = {
        "application_name": "Go開発者",
        "company_name": "Backend Ltd",
        "salary": 2800,
        "employment_type_cd": 1,
        "fee": 0.03
    }

    response = client.post("/api/v1/jobs", json=new_job)

    assert response.status_code == 200
    data = response.json()
    assert data["application_name"] == "Go開発者"
    assert data["job_id"] == 3  # 新しいID


def test_async_job_update():
    """非同期求人更新テスト"""
    update_data = {
        "salary": 3000,
        "company_name": "Updated Tech Corp"
    }

    response = client.put("/api/v1/jobs/1", json=update_data)

    assert response.status_code == 200
    data = response.json()
    assert data["salary"] == 3000
    assert data["company_name"] == "Updated Tech Corp"


def test_async_job_delete():
    """非同期求人削除テスト"""
    response = client.delete("/api/v1/jobs/2")

    assert response.status_code == 200
    data = response.json()
    assert "deleted successfully" in data["message"]


def test_async_score_calculation():
    """非同期スコア計算テスト"""
    response = client.post("/api/v1/jobs/1/score")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == 1
    assert data["score"] > 0
    assert data["score_type"] == "basic"


def test_async_personalized_score():
    """パーソナライズスコア計算テスト"""
    response = client.post("/api/v1/jobs/1/score?user_id=5")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == 1
    assert data["score_type"] == "personalized"
    assert data["user_id"] == 5


def test_async_batch_start():
    """非同期バッチ開始テスト"""
    response = client.post("/api/v1/batches/start?batch_type=scoring")

    assert response.status_code == 200
    data = response.json()
    assert "Batch scoring started" in data["message"]
    assert "batch_id" in data


def test_async_batch_status():
    """非同期バッチステータステスト"""
    # まずバッチを開始
    start_response = client.post("/api/v1/batches/start")
    batch_id = start_response.json()["batch_id"]

    # ステータス確認
    response = client.get(f"/api/v1/batches/{batch_id}/status")

    assert response.status_code == 200
    data = response.json()
    assert data["batch_id"] == batch_id
    assert data["status"] in ["running", "completed"]
    assert 0 <= data["progress"] <= 100


def test_async_error_handling():
    """非同期エラーハンドリングテスト"""
    # 存在しない求人
    response = client.get("/api/v1/jobs/999")
    assert response.status_code == 404

    # 存在しないバッチ
    response = client.get("/api/v1/batches/invalid_batch_id/status")
    assert response.status_code == 404


def test_async_concurrent_requests():
    """同時リクエストテスト（並行処理）"""
    import concurrent.futures
    import threading

    def make_request(job_id):
        response = client.get(f"/api/v1/jobs/{job_id}")
        return response.status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(make_request, 1) for _ in range(10)]
        results = [future.result() for future in concurrent.futures.as_completed(futures)]

    # すべてのリクエストが成功
    assert all(status == 200 for status in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])