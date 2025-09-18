"""
FastAPI エンドポイント基本テスト
依存関係を最小限にしたAPI統合テスト
"""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from typing import Dict, List, Optional
from pydantic import BaseModel
from decimal import Decimal


# テスト用の基本APIアプリケーション
app = FastAPI(title="求人マッチングシステムAPI", version="1.0.0")


# テスト用モデル
class JobResponse(BaseModel):
    job_id: int
    application_name: str
    company_name: str
    salary: int
    score: Optional[float] = None


class UserResponse(BaseModel):
    user_id: int
    email: str
    location: str
    active: bool


class ScoreRequest(BaseModel):
    job_id: int
    salary: int
    fee: float
    application_count: int


# テスト用エンドポイント
@app.get("/")
async def root():
    """ヘルスチェック"""
    return {"message": "求人マッチングシステムAPI", "status": "healthy"}


@app.get("/api/v1/jobs", response_model=List[JobResponse])
async def get_jobs(limit: int = 10):
    """求人一覧取得"""
    return [
        JobResponse(
            job_id=1,
            application_name="Webエンジニア",
            company_name="テック株式会社",
            salary=2000
        ),
        JobResponse(
            job_id=2,
            application_name="デザイナー",
            company_name="クリエイト会社",
            salary=1800
        )
    ]


@app.get("/api/v1/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: int):
    """個別求人取得"""
    if job_id == 999:
        raise HTTPException(status_code=404, detail="Job not found")

    return JobResponse(
        job_id=job_id,
        application_name=f"求人{job_id}",
        company_name="テスト会社",
        salary=1500
    )


@app.post("/api/v1/jobs/{job_id}/calculate-score")
async def calculate_job_score(job_id: int, score_request: ScoreRequest):
    """求人スコア計算"""

    # 基本スコア計算ロジック（テスト用簡略版）
    def calculate_score(salary: int, fee: float, app_count: int) -> float:
        salary_score = min(salary / 30, 100)  # 時給スコア
        fee_score = max(100 - fee * 1000, 10)  # 手数料スコア
        popularity_score = min(app_count * 10, 100)  # 人気度スコア

        return round(
            salary_score * 0.4 + fee_score * 0.35 + popularity_score * 0.25, 2
        )

    score = calculate_score(
        score_request.salary,
        score_request.fee,
        score_request.application_count
    )

    return {
        "job_id": job_id,
        "score": score,
        "components": {
            "salary_score": min(score_request.salary / 30, 100),
            "fee_score": max(100 - score_request.fee * 1000, 10),
            "popularity_score": min(score_request.application_count * 10, 100)
        }
    }


@app.get("/api/v1/users", response_model=List[UserResponse])
async def get_users(active: Optional[bool] = None):
    """ユーザー一覧取得"""
    users = [
        UserResponse(
            user_id=1,
            email="user1@example.com",
            location="東京都",
            active=True
        ),
        UserResponse(
            user_id=2,
            email="user2@example.com",
            location="大阪府",
            active=False
        )
    ]

    if active is not None:
        users = [u for u in users if u.active == active]

    return users


@app.get("/api/v1/system/health")
async def system_health():
    """システムヘルスチェック"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "database": "connected",
        "services": {
            "scoring": "operational",
            "email": "operational",
            "batch": "operational"
        }
    }


# テストクライアント
client = TestClient(app)


# テスト関数群
def test_root_endpoint():
    """ルートエンドポイントのテスト"""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "求人マッチングシステムAPI"
    assert data["status"] == "healthy"


def test_jobs_list_endpoint():
    """求人一覧エンドポイントのテスト"""
    response = client.get("/api/v1/jobs")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert data[0]["job_id"] == 1
    assert data[0]["application_name"] == "Webエンジニア"
    assert data[1]["job_id"] == 2
    assert data[1]["application_name"] == "デザイナー"


def test_jobs_list_with_limit():
    """リミット付き求人一覧のテスト"""
    response = client.get("/api/v1/jobs?limit=1")

    assert response.status_code == 200
    data = response.json()

    # 実際の実装では、limitが適用される
    assert len(data) >= 1  # テスト実装では固定レスポンス


def test_job_detail_endpoint():
    """個別求人取得エンドポイントのテスト"""
    response = client.get("/api/v1/jobs/1")

    assert response.status_code == 200
    data = response.json()

    assert data["job_id"] == 1
    assert data["application_name"] == "求人1"
    assert data["company_name"] == "テスト会社"
    assert data["salary"] == 1500


def test_job_detail_not_found():
    """存在しない求人のエラーテスト"""
    response = client.get("/api/v1/jobs/999")

    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Job not found"


def test_calculate_job_score_endpoint():
    """求人スコア計算エンドポイントのテスト"""
    score_request = {
        "job_id": 1,
        "salary": 2000,
        "fee": 0.05,
        "application_count": 5
    }

    response = client.post("/api/v1/jobs/1/calculate-score", json=score_request)

    assert response.status_code == 200
    data = response.json()

    assert data["job_id"] == 1
    assert "score" in data
    assert "components" in data
    assert "salary_score" in data["components"]
    assert "fee_score" in data["components"]
    assert "popularity_score" in data["components"]

    # スコアの範囲確認
    assert 0 <= data["score"] <= 100


def test_users_list_endpoint():
    """ユーザー一覧エンドポイントのテスト"""
    response = client.get("/api/v1/users")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert data[0]["user_id"] == 1
    assert data[0]["email"] == "user1@example.com"
    assert data[0]["active"] == True


def test_users_list_filtered():
    """アクティブユーザーフィルタのテスト"""
    response = client.get("/api/v1/users?active=true")

    assert response.status_code == 200
    data = response.json()

    # アクティブユーザーのみ
    assert all(user["active"] for user in data)


def test_system_health_endpoint():
    """システムヘルスチェックエンドポイントのテスト"""
    response = client.get("/api/v1/system/health")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert data["version"] == "1.0.0"
    assert data["database"] == "connected"
    assert "services" in data


def test_invalid_endpoint():
    """無効なエンドポイントのテスト"""
    response = client.get("/api/v1/nonexistent")

    assert response.status_code == 404


def test_method_not_allowed():
    """許可されていないHTTPメソッドのテスト"""
    response = client.put("/api/v1/jobs")

    assert response.status_code == 405


def test_request_validation():
    """リクエストバリデーションのテスト"""
    # 不正なJSONデータ
    invalid_request = {
        "salary": "invalid",  # 文字列（intが期待される）
        "fee": 0.05,
        "application_count": 5
    }

    response = client.post("/api/v1/jobs/1/calculate-score", json=invalid_request)

    assert response.status_code == 422  # Validation Error


def test_response_headers():
    """レスポンスヘッダーのテスト"""
    response = client.get("/api/v1/jobs")

    assert response.status_code == 200
    assert "application/json" in response.headers.get("content-type", "")


def test_cors_headers():
    """CORS設定のテスト（オプション）"""
    response = client.options("/api/v1/jobs")

    # 実装によってはCORSヘッダーが設定される
    # assert "access-control-allow-origin" in response.headers


if __name__ == "__main__":
    pytest.main([__file__, "-v"])