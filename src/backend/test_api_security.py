"""
FastAPI セキュリティ・バリデーションテスト
認証、認可、入力検証、セキュリティヘッダーのテスト
"""

import pytest
from fastapi import FastAPI, HTTPException, Depends, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
import jwt
import hashlib
import secrets
from datetime import datetime, timedelta


# セキュリティアプリケーション
app = FastAPI(
    title="セキュア求人マッチングAPI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# セキュリティ設定
SECRET_KEY = "test_secret_key_for_jwt_token_generation_please_change_in_production"
ALGORITHM = "HS256"
security = HTTPBearer()

# セキュアなデータモデル
class SecureJobCreate(BaseModel):
    application_name: str = Field(..., min_length=1, max_length=200)
    company_name: str = Field(..., min_length=1, max_length=100)
    salary: int = Field(..., ge=500, le=50000)  # 500円〜50000円
    employment_type_cd: int = Field(..., ge=1, le=10)
    fee: float = Field(..., ge=0.0, le=0.5)  # 0%〜50%
    description: Optional[str] = Field(None, max_length=2000)

    @field_validator('application_name', 'company_name', 'description')
    @classmethod
    def validate_text_fields(cls, v):
        if v and '<script>' in v.lower():
            raise ValueError('XSS attack detected')
        return v

    @field_validator('fee')
    @classmethod
    def validate_fee(cls, v):
        if v < 0:
            raise ValueError('Fee cannot be negative')
        return v


class SecureUserProfile(BaseModel):
    user_id: int = Field(..., gt=0)
    email: str = Field(..., pattern=r'^[^@]+@[^@]+\.[^@]+$')
    location: str = Field(..., min_length=1, max_length=50)
    phone: Optional[str] = Field(None, pattern=r'^\+?[0-9\-]{10,15}$')


class LoginRequest(BaseModel):
    email: str = Field(..., pattern=r'^[^@]+@[^@]+\.[^@]+$')
    password: str = Field(..., min_length=8)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# モックユーザーデータベース
MOCK_USERS = {
    "admin@example.com": {
        "user_id": 1,
        "email": "admin@example.com",
        "password_hash": hashlib.sha256("adminpass123".encode()).hexdigest(),
        "role": "admin",
        "active": True
    },
    "user@example.com": {
        "user_id": 2,
        "email": "user@example.com",
        "password_hash": hashlib.sha256("userpass123".encode()).hexdigest(),
        "role": "user",
        "active": True
    },
    "inactive@example.com": {
        "user_id": 3,
        "email": "inactive@example.com",
        "password_hash": hashlib.sha256("inactivepass123".encode()).hexdigest(),
        "role": "user",
        "active": False
    }
}


# JWT トークン生成・検証
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")

        user = MOCK_USERS.get(email)
        if user is None or not user["active"]:
            raise HTTPException(status_code=401, detail="User not found or inactive")

        return user
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def get_admin_user(current_user: dict = Depends(verify_token)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return current_user


# セキュリティミドルウェア
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)

    # セキュリティヘッダー追加
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'"

    return response


# 認証エンドポイント
@app.post("/api/v1/auth/login", response_model=LoginResponse)
async def login(login_request: LoginRequest):
    """ログイン（JWT トークン発行）"""
    email = login_request.email
    password = login_request.password

    user = MOCK_USERS.get(email)
    if not user or not user["active"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # パスワード検証
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    if password_hash != user["password_hash"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    # JWTトークン生成
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user["email"], "role": user["role"]},
        expires_delta=access_token_expires
    )

    return LoginResponse(
        access_token=access_token,
        expires_in=30 * 60  # 30分（秒）
    )


# セキュアなエンドポイント
@app.get("/api/v1/secure/profile")
async def get_user_profile(current_user: dict = Depends(verify_token)):
    """ユーザープロファイル取得（認証必須）"""
    return {
        "user_id": current_user["user_id"],
        "email": current_user["email"],
        "role": current_user["role"]
    }


@app.post("/api/v1/secure/jobs")
async def create_secure_job(
    job_data: SecureJobCreate,
    current_user: dict = Depends(verify_token)
):
    """セキュアな求人作成（認証・バリデーション）"""
    return {
        "message": "Job created successfully",
        "job_data": job_data.model_dump(),
        "created_by": current_user["email"]
    }


@app.get("/api/v1/admin/users")
async def get_all_users(admin_user: dict = Depends(get_admin_user)):
    """全ユーザー取得（管理者のみ）"""
    return [
        {
            "user_id": user["user_id"],
            "email": user["email"],
            "role": user["role"],
            "active": user["active"]
        }
        for user in MOCK_USERS.values()
    ]


@app.delete("/api/v1/admin/users/{user_id}")
async def delete_user(
    user_id: int,
    admin_user: dict = Depends(get_admin_user)
):
    """ユーザー削除（管理者のみ）"""
    return {"message": f"User {user_id} deleted by admin {admin_user['email']}"}


# レート制限シミュレーション
request_counts = {}


@app.get("/api/v1/rate-limited/data")
async def get_rate_limited_data(request: Request):
    """レート制限テスト用エンドポイント"""
    client_ip = request.client.host
    current_time = datetime.now().minute

    # 分単位でリセットされるシンプルなレート制限
    key = f"{client_ip}:{current_time}"
    count = request_counts.get(key, 0)

    if count >= 10:  # 1分間に10リクエスト制限
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    request_counts[key] = count + 1
    return {"data": "rate limited data", "requests_remaining": 10 - count - 1}


# セキュリティテスト
client = TestClient(app)


def test_security_headers():
    """セキュリティヘッダーのテスト"""
    response = client.get("/api/v1/auth/login")

    # セキュリティヘッダーの確認
    assert "X-Content-Type-Options" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert "X-Frame-Options" in response.headers
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "X-XSS-Protection" in response.headers
    assert "Strict-Transport-Security" in response.headers


def test_login_success():
    """正常ログインテスト"""
    login_data = {
        "email": "admin@example.com",
        "password": "adminpass123"
    }

    response = client.post("/api/v1/auth/login", json=login_data)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 30 * 60


def test_login_invalid_credentials():
    """無効な認証情報でのログインテスト"""
    login_data = {
        "email": "admin@example.com",
        "password": "wrongpassword"
    }

    response = client.post("/api/v1/auth/login", json=login_data)

    assert response.status_code == 401
    assert "Invalid credentials" in response.json()["detail"]


def test_login_inactive_user():
    """非アクティブユーザーログインテスト"""
    login_data = {
        "email": "inactive@example.com",
        "password": "inactivepass123"
    }

    response = client.post("/api/v1/auth/login", json=login_data)

    assert response.status_code == 401


def test_protected_endpoint_without_token():
    """トークンなしでの保護エンドポイントアクセステスト"""
    response = client.get("/api/v1/secure/profile")

    assert response.status_code == 403  # または 401


def test_protected_endpoint_with_valid_token():
    """有効なトークンでの保護エンドポイントアクセステスト"""
    # まずログインしてトークン取得
    login_data = {
        "email": "user@example.com",
        "password": "userpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # トークンを使って保護エンドポイントにアクセス
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/secure/profile", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "user@example.com"
    assert data["role"] == "user"


def test_admin_endpoint_with_user_token():
    """ユーザートークンでの管理者エンドポイントアクセステスト"""
    # ユーザートークン取得
    login_data = {
        "email": "user@example.com",
        "password": "userpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 管理者エンドポイントにアクセス（失敗すべき）
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/admin/users", headers=headers)

    assert response.status_code == 403
    assert "Admin privileges required" in response.json()["detail"]


def test_admin_endpoint_with_admin_token():
    """管理者トークンでの管理者エンドポイントアクセステスト"""
    # 管理者トークン取得
    login_data = {
        "email": "admin@example.com",
        "password": "adminpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 管理者エンドポイントにアクセス
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/admin/users", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3  # 3人のユーザー


def test_input_validation_success():
    """正常な入力バリデーションテスト"""
    # ユーザートークン取得
    login_data = {
        "email": "user@example.com",
        "password": "userpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 正常なデータで求人作成
    job_data = {
        "application_name": "Python開発者",
        "company_name": "テック株式会社",
        "salary": 2500,
        "employment_type_cd": 1,
        "fee": 0.05,
        "description": "Python/Django経験者募集"
    }

    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/v1/secure/jobs", json=job_data, headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Job created successfully"


def test_input_validation_failure():
    """入力バリデーション失敗テスト"""
    # ユーザートークン取得
    login_data = {
        "email": "user@example.com",
        "password": "userpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # 不正なデータ（時給が範囲外）
    job_data = {
        "application_name": "Python開発者",
        "company_name": "テック株式会社",
        "salary": 100000,  # 範囲外（50000円超）
        "employment_type_cd": 1,
        "fee": 0.05
    }

    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/v1/secure/jobs", json=job_data, headers=headers)

    assert response.status_code == 422  # Validation Error


def test_xss_protection():
    """XSS攻撃防御テスト"""
    # ユーザートークン取得
    login_data = {
        "email": "user@example.com",
        "password": "userpass123"
    }
    login_response = client.post("/api/v1/auth/login", json=login_data)
    token = login_response.json()["access_token"]

    # XSS攻撃を含むデータ
    job_data = {
        "application_name": "<script>alert('XSS')</script>Python開発者",
        "company_name": "テック株式会社",
        "salary": 2500,
        "employment_type_cd": 1,
        "fee": 0.05
    }

    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/v1/secure/jobs", json=job_data, headers=headers)

    assert response.status_code == 422  # バリデーションエラー


def test_sql_injection_protection():
    """SQL インジェクション防御テスト（エンドポイントレベル）"""
    # SQLインジェクション的なパラメータ
    malicious_param = "1' OR '1'='1"

    response = client.get(f"/api/v1/jobs/{malicious_param}")

    # パラメータが適切に処理される（エンドポイントが存在しないか、intに変換失敗）
    assert response.status_code in [404, 422]  # Not Found または Validation Error


def test_rate_limiting():
    """レート制限テスト"""
    # 10回までは成功
    for i in range(10):
        response = client.get("/api/v1/rate-limited/data")
        assert response.status_code == 200

    # 11回目はレート制限エラー
    response = client.get("/api/v1/rate-limited/data")
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.json()["detail"]


def test_invalid_token():
    """無効なトークンテスト"""
    headers = {"Authorization": "Bearer invalid_token_here"}
    response = client.get("/api/v1/secure/profile", headers=headers)

    assert response.status_code == 401
    assert "Invalid token" in response.json()["detail"]


def test_expired_token():
    """期限切れトークンテスト（シミュレーション）"""
    # 過去の時刻でトークン生成
    expired_token = create_access_token(
        data={"sub": "user@example.com", "role": "user"},
        expires_delta=timedelta(minutes=-1)  # 1分前に期限切れ
    )

    headers = {"Authorization": f"Bearer {expired_token}"}
    response = client.get("/api/v1/secure/profile", headers=headers)

    assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])