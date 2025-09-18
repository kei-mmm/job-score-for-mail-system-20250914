"""
pytest共通設定とフィクスチャ
"""
import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime
import uuid

from app.main import app
from app.core.database import Base, get_db
from app.core.config import settings
from app.models.user import Users, UserProfiles
from app.models.master import PrefectureMaster, CityMaster, EmploymentTypeMaster
from app.services.user_service import UserService
from app.schemas.user import UserCreate

# テスト用データベース設定
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine
)

@pytest.fixture(scope="session")
def event_loop():
    """イベントループのセットアップ"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def db():
    """テスト用データベースセッション"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        # マスターデータの投入
        setup_master_data(db)
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db):
    """FastAPIテストクライアント"""
    def override_get_db():
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def test_user_data():
    """テスト用ユーザーデータ"""
    return UserCreate(
        email="test@example.com",
        password="TestPass123!",
        age_range="20-24",
        gender="男性"
    )

@pytest.fixture
def test_user(db, test_user_data):
    """テスト用ユーザー（DB登録済み）"""
    user_service = UserService(db)
    user = asyncio.run(user_service.create_user(test_user_data))
    return {
        "user_id": user.user_id,
        "email": user.email,
        "password": test_user_data.password
    }

@pytest.fixture
def auth_headers(client, test_user):
    """認証ヘッダー生成"""
    response = client.post("/api/v1/auth/login", json={
        "email": test_user["email"],
        "password": test_user["password"]
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def mock_openai_api(monkeypatch):
    """OpenAI APIのモック"""
    def mock_generate_email_subject(*args, **kwargs):
        return {
            "choices": [{
                "message": {
                    "content": "🎯 テスト用メール件名"
                }
            }],
            "usage": {
                "total_tokens": 50
            }
        }

    monkeypatch.setattr(
        "app.services.email_service.openai_client.chat.completions.create",
        mock_generate_email_subject
    )

@pytest.fixture
def sample_jobs_data():
    """テスト用求人データ"""
    return [
        {
            "job_id": 1,
            "application_name": "コンビニスタッフ募集",
            "company_name": "セブンイレブン 渋谷店",
            "min_salary": 1200,
            "max_salary": 1400,
            "pref_cd": 13,
            "city_cd": 13113,
            "employment_type_cd": 1,
            "is_delivery": True,
            "score": 85000
        },
        {
            "job_id": 2,
            "application_name": "飲食店ホールスタッフ",
            "company_name": "居酒屋 和楽",
            "min_salary": 1100,
            "max_salary": 1600,
            "pref_cd": 13,
            "city_cd": 13104,
            "employment_type_cd": 1,
            "is_delivery": True,
            "score": 92000
        }
    ]

def setup_master_data(db):
    """マスターデータのセットアップ"""
    # 都道府県マスター
    prefectures = [
        PrefectureMaster(
            pref_cd=13,
            name="東京都",
            region="関東",
            url_segment="tokyo"
        ),
        PrefectureMaster(
            pref_cd=27,
            name="大阪府",
            region="関西",
            url_segment="osaka"
        )
    ]

    for pref in prefectures:
        db.add(pref)

    # 市区町村マスター
    cities = [
        CityMaster(
            city_cd=13113,
            pref_cd=13,
            pref_name="東京都",
            name="渋谷区",
            latitude=35.6598,
            longitude=139.7006
        ),
        CityMaster(
            city_cd=13104,
            pref_cd=13,
            pref_name="東京都",
            name="新宿区",
            latitude=35.6938,
            longitude=139.7036
        )
    ]

    for city in cities:
        db.add(city)

    # 雇用形態マスター
    employment_types = [
        EmploymentTypeMaster(
            employment_type_cd=1,
            name="アルバイト",
            group_cd="parttime"
        ),
        EmploymentTypeMaster(
            employment_type_cd=2,
            name="パート",
            group_cd="parttime"
        )
    ]

    for emp_type in employment_types:
        db.add(emp_type)

    db.commit()

# テスト用デコレータ
def async_test(func):
    """非同期テスト用デコレータ"""
    def wrapper(*args, **kwargs):
        return asyncio.run(func(*args, **kwargs))
    return wrapper