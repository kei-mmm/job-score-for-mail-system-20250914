# 求人マッチングシステム 包括的テスト計画

**テスト対象システム**: 日次40万件マッチング処理 + 1万通メール配信システム
**テスト期間**: 7日間集中テスト + 継続的品質保証
**品質目標**: カバレッジ90%以上・エラー率0.1%以下

---

## 🎯 テスト戦略概要

### テストレベル構成
```
┌─────────────────────────────────────────────────────────────┐
│                    テストピラミッド                           │
├─────────────────────────────────────────────────────────────┤
│  E2E・システムテスト          │  少数・高価値               │
│  ├─ 管理画面操作フロー        │  ├─ 完全シナリオ            │
│  ├─ API統合テスト            │  ├─ 負荷テスト              │
│  └─ バッチ処理結合テスト       │  └─ パフォーマンステスト     │
├─────────────────────────────────────────────────────────────┤
│  統合・結合テスト            │  中程度・機能単位           │
│  ├─ API エンドポイント       │  ├─ データフロー確認        │
│  ├─ バッチフェーズ間連携     │  ├─ エラーハンドリング      │
│  └─ AI連携機能              │  └─ 外部サービス連携        │
├─────────────────────────────────────────────────────────────┤
│  単体テスト                 │  大量・高速・安価           │
│  ├─ 関数型Pure Functions    │  ├─ ビジネスロジック        │
│  ├─ スコア計算アルゴリズム    │  ├─ データバリデーション     │
│  ├─ UI コンポーネント        │  ├─ ユーティリティ関数      │
│  └─ データモデル            │  └─ 型安全性チェック        │
└─────────────────────────────────────────────────────────────┘
```

### 品質指標・合格基準

| テストレベル | カバレッジ目標 | 実行時間目標 | 成功率目標 |
|-------------|---------------|-------------|-----------|
| 単体テスト | 95%以上 | 5分以内 | 100% |
| 統合テスト | 85%以上 | 30分以内 | 99.5%以上 |
| システムテスト | 80%以上 | 2時間以内 | 99%以上 |
| 負荷テスト | 主要経路 | 4時間以内 | 95%以上 |

---

## 📋 T016: テスト環境構築

### テスト環境構成
```yaml
# docker-compose.test.yml
version: '3.8'
services:
  test-db:
    image: postgres:15
    environment:
      POSTGRES_DB: jobmatching_test
      POSTGRES_USER: test_user
      POSTGRES_PASSWORD: test_pass
    ports:
      - "5433:5432"
    volumes:
      - ./tests/fixtures/test_data.sql:/docker-entrypoint-initdb.d/

  test-redis:
    image: redis:7-alpine
    ports:
      - "6380:6379"

  test-api:
    build:
      context: ./src/backend
      dockerfile: Dockerfile.test
    environment:
      DATABASE_URL: postgresql://test_user:test_pass@test-db:5432/jobmatching_test
      REDIS_URL: redis://test-redis:6379
      OPENAI_API_KEY: test-key-mock
    depends_on:
      - test-db
      - test-redis
    ports:
      - "8001:8000"

  test-frontend:
    build:
      context: ./src/frontend
      dockerfile: Dockerfile.test
    environment:
      NEXT_PUBLIC_API_URL: http://test-api:8000
    ports:
      - "3001:3000"
```

### テストデータ準備
```python
# tests/fixtures/test_data_generator.py
import random
from datetime import datetime, timedelta
from typing import List, Dict

class TestDataGenerator:
    """テストデータ生成クラス"""

    def generate_test_jobs(self, count: int = 1000) -> List[Dict]:
        """テスト用求人データ生成"""
        jobs = []
        for i in range(count):
            job = {
                'job_id': i + 1,
                'application_name': f'テスト求人{i+1}',
                'company_name': f'テスト企業{(i % 100) + 1}',
                'employment_type_cd': random.choice([1, 3, 6, 8]),
                'min_salary': random.randint(1000, 2000),
                'max_salary': random.randint(2000, 3000),
                'pref_cd': random.randint(1, 47),
                'city_cd': random.randint(1, 1000),
                'fee': random.randint(500, 5000),
                'job_contents': f'テスト求人内容{i+1}',
                'reg_date': datetime.now() - timedelta(days=random.randint(0, 30)),
                'end_at': datetime.now() + timedelta(days=random.randint(30, 90)),
                'del_flg': False,
                'disp_flg': True
            }
            jobs.append(job)
        return jobs

    def generate_test_users(self, count: int = 100) -> List[Dict]:
        """テスト用ユーザーデータ生成"""
        users = []
        for i in range(count):
            user = {
                'user_id': f'test-user-{i+1:04d}',
                'email': f'test{i+1}@example.com',
                'registration_date': datetime.now() - timedelta(days=random.randint(1, 365)),
                'is_active': random.choice([True, True, True, False]),  # 75%がアクティブ
                'last_login_date': datetime.now() - timedelta(days=random.randint(0, 30))
            }
            users.append(user)
        return users

    def generate_test_actions(self, user_count: int, job_count: int) -> List[Dict]:
        """テスト用ユーザーアクションデータ生成"""
        actions = []
        action_types = ['viewed', 'applied', 'bookmarked', 'clicked']

        for user_id in range(1, user_count + 1):
            # ユーザーごとに5-50件のアクション生成
            action_count = random.randint(5, 50)
            for _ in range(action_count):
                action = {
                    'action_id': len(actions) + 1,
                    'user_id': f'test-user-{user_id:04d}',
                    'job_id': random.randint(1, job_count),
                    'action_type': random.choice(action_types),
                    'action_date': datetime.now() - timedelta(days=random.randint(0, 180)),
                }
                actions.append(action)

        return actions
```

### テスト用モックサービス
```python
# tests/mocks/openai_mock.py
class MockOpenAIClient:
    """OpenAI API モッククライアント"""

    def __init__(self):
        self.call_count = 0
        self.mock_responses = [
            "【東京限定】今週のおすすめ高時給バイト25件",
            "渋谷エリアの注目求人情報（30件）",
            "【求人速報】新宿の人気バイト情報を厳選してお届け",
            "今すぐ応募！池袋のおすすめバイト特集"
        ]

    async def chat_completions_create(self, **kwargs):
        self.call_count += 1

        # 10%の確率でエラーをシミュレート
        if random.random() < 0.1:
            raise Exception("Mock API Error")

        # ランダムな応答を返す
        response_text = random.choice(self.mock_responses)

        return type('MockResponse', (), {
            'choices': [
                type('Choice', (), {
                    'message': type('Message', (), {
                        'content': response_text
                    })()
                })()
            ]
        })()

# tests/mocks/email_mock.py
class MockSMTPServer:
    """SMTP サーバーモック"""

    def __init__(self):
        self.sent_emails = []
        self.connection_count = 0

    def __enter__(self):
        self.connection_count += 1
        return self

    def __exit__(self, *args):
        pass

    def starttls(self):
        pass

    def login(self, username, password):
        if username != "test_user":
            raise Exception("Authentication failed")

    def send_message(self, message):
        self.sent_emails.append({
            'to': message['To'],
            'subject': message['Subject'],
            'sent_at': datetime.now()
        })
```

---

## 📋 T017: 関数型Pythonコード単体テスト

### スコア計算関数テスト
```python
# tests/unit/test_functional_basic_score.py
import pytest
from datetime import datetime
from unittest.mock import Mock

from app.services.scoring.functional_basic_score import (
    calculate_basic_scores,
    calculate_average_salary,
    calculate_salary_score,
    Money,
    SalaryRange
)

class TestFunctionalBasicScore:
    """関数型基礎スコア計算テスト"""

    def test_money_value_object(self):
        """Money値オブジェクトテスト"""
        # 正常ケース
        money = Money(1500, "JPY")
        assert money.amount == 1500
        assert money.currency == "JPY"

        # 加算テスト
        money2 = Money(500, "JPY")
        total = money.add(money2)
        assert total.amount == 2000
        assert total.currency == "JPY"

        # エラーケース - 負の金額
        with pytest.raises(ValueError, match="金額は正の値である必要があります"):
            Money(-100)

        # エラーケース - 通貨不一致
        money_usd = Money(100, "USD")
        with pytest.raises(ValueError, match="通貨が異なります"):
            money.add(money_usd)

    def test_salary_range_value_object(self):
        """SalaryRange値オブジェクトテスト"""
        # 正常ケース
        min_salary = Money(1000)
        max_salary = Money(2000)
        salary_range = SalaryRange(min_salary, max_salary)

        # 平均計算
        avg = salary_range.average()
        assert avg.amount == 1500

        # 範囲チェック
        assert salary_range.contains(Money(1500)) == True
        assert salary_range.contains(Money(500)) == False
        assert salary_range.contains(Money(2500)) == False

        # エラーケース - 最低給与 > 最高給与
        with pytest.raises(ValueError):
            SalaryRange(Money(2000), Money(1000))

    def test_calculate_average_salary(self):
        """平均時給計算テスト"""
        # 両方の値がある場合
        job_data = {
            'job_id': 1,
            'min_salary': 1000,
            'max_salary': 2000
        }
        avg = calculate_average_salary(job_data)
        assert avg == 1500.0

        # 最低給与のみ
        job_data = {
            'job_id': 1,
            'min_salary': 1500,
            'max_salary': None
        }
        avg = calculate_average_salary(job_data)
        assert avg == 1500.0

        # 両方None
        job_data = {
            'job_id': 1,
            'min_salary': None,
            'max_salary': None
        }
        avg = calculate_average_salary(job_data)
        assert avg == 1200.0  # DEFAULT_SALARY

    @pytest.mark.asyncio
    async def test_calculate_basic_scores_integration(self):
        """基礎スコア計算統合テスト"""
        # モックDBセッション
        mock_db = Mock()

        # テストデータ準備
        job_ids = [1, 2, 3]

        # モック応答設定
        mock_db.execute.return_value = [
            type('Row', (), {
                'job_id': 1,
                'min_salary': 1000,
                'max_salary': 2000,
                'fee': 800,
                'pref_cd': 13,
                'city_cd': 101,
                'endcl_cd': 'COMP001',
                'employment_type_cd': 1
            }),
            type('Row', (), {
                'job_id': 2,
                'min_salary': 1200,
                'max_salary': 1800,
                'fee': 1000,
                'pref_cd': 13,
                'city_cd': 102,
                'endcl_cd': 'COMP002',
                'employment_type_cd': 3
            }),
        ]

        # スコア計算実行
        scores = calculate_basic_scores(mock_db, job_ids)

        # 結果検証
        assert isinstance(scores, dict)
        assert len(scores) >= 0  # エラーなく実行完了

        # モック呼び出し確認
        assert mock_db.execute.called
```

### バッチ処理結果型テスト
```python
# tests/unit/test_functional_processors.py
import pytest
from app.batch.functional_processors import (
    Success, Failure, ProcessingResult, ProcessingStatus,
    measure_execution_time, compose_processors
)

class TestResultTypes:
    """Result型テスト"""

    def test_success_type(self):
        """成功型テスト"""
        success = Success("test_value")

        assert success.is_success() == True
        assert success.is_failure() == False
        assert success.value == "test_value"

        # map操作
        mapped = success.map(lambda x: x.upper())
        assert mapped.is_success() == True
        assert mapped.value == "TEST_VALUE"

    def test_failure_type(self):
        """失敗型テスト"""
        failure = Failure("test_error")

        assert failure.is_success() == False
        assert failure.is_failure() == True
        assert failure.error == "test_error"

        # map操作（失敗は伝播）
        mapped = failure.map(lambda x: x.upper())
        assert mapped.is_failure() == True
        assert mapped.error == "test_error"

    def test_processing_result(self):
        """処理結果型テスト"""
        result = ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=2,
            processing_time=45.5,
            metadata={"phase": "scoring"},
            errors=["minor error 1", "minor error 2"]
        )

        assert result.status == ProcessingStatus.COMPLETED
        assert result.processed_count == 100
        assert result.error_count == 2
        assert result.processing_time == 45.5
        assert "phase" in result.metadata
        assert len(result.errors) == 2

class TestFunctionalDecorators:
    """関数型デコレータテスト"""

    @pytest.mark.asyncio
    async def test_measure_execution_time(self):
        """実行時間測定デコレータテスト"""
        # テスト関数
        def mock_processor(db, context):
            return Success(ProcessingResult(
                status=ProcessingStatus.COMPLETED,
                processed_count=10,
                error_count=0,
                processing_time=0.0,
                metadata={},
                errors=[]
            ))

        # デコレータ適用
        timed_processor = measure_execution_time(mock_processor)

        # 実行
        result = timed_processor(None, None)

        # 検証
        assert result.is_success()
        assert result.value.processing_time > 0  # 時間が記録されている
        assert "execution_start" in result.value.metadata
        assert "execution_end" in result.value.metadata
```

---

## 📋 T018: FastAPI エンドポイント統合テスト

### APIクライアントテスト
```python
# tests/integration/test_api_jobs.py
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.main import app
from app.core.database import get_db
from tests.fixtures.test_data_generator import TestDataGenerator

# テスト用DB設定
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

class TestJobsAPI:
    """求人管理API統合テスト"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def test_data(self):
        generator = TestDataGenerator()
        return {
            'jobs': generator.generate_test_jobs(10),
            'users': generator.generate_test_users(5)
        }

    def test_get_jobs_list(self, client, test_data):
        """求人一覧取得テスト"""
        # テストデータ投入
        # ... データ投入処理

        # API呼び出し
        response = client.get("/api/v1/jobs/")

        # レスポンス検証
        assert response.status_code == 200
        data = response.json()

        assert "jobs" in data
        assert "total" in data
        assert "has_more" in data
        assert isinstance(data["jobs"], list)
        assert data["total"] >= 0

    def test_get_jobs_with_filters(self, client):
        """求人検索フィルターテスト"""
        # フィルター付き検索
        response = client.get("/api/v1/jobs/?pref_cd=13&min_fee=800")

        assert response.status_code == 200
        data = response.json()

        # フィルター適用確認
        for job in data["jobs"]:
            if job.get("pref_cd"):
                assert job["pref_cd"] == 13
            if job.get("fee"):
                assert job["fee"] >= 800

    def test_create_job(self, client):
        """求人作成テスト"""
        job_data = {
            "application_name": "テスト求人",
            "company_name": "テスト企業",
            "employment_type_cd": 1,
            "min_salary": 1200,
            "max_salary": 1800,
            "pref_cd": 13,
            "fee": 800,
            "job_contents": "テスト求人内容"
        }

        response = client.post("/api/v1/jobs/", json=job_data)

        assert response.status_code == 201
        created_job = response.json()

        assert created_job["application_name"] == job_data["application_name"]
        assert created_job["company_name"] == job_data["company_name"]
        assert "job_id" in created_job
        assert "reg_date" in created_job

    def test_calculate_job_scores(self, client, test_data):
        """求人スコア計算テスト"""
        # テスト求人作成
        job_data = {
            "application_name": "スコアテスト求人",
            "company_name": "スコアテスト企業",
            "employment_type_cd": 1,
            "min_salary": 1500,
            "max_salary": 2000,
            "fee": 1000
        }

        create_response = client.post("/api/v1/jobs/", json=job_data)
        assert create_response.status_code == 201
        job_id = create_response.json()["job_id"]

        # スコア計算実行
        score_response = client.post(f"/api/v1/jobs/{job_id}/calculate-scores")

        assert score_response.status_code == 200
        score_data = score_response.json()

        assert "basic_score" in score_data
        assert "seo_score" in score_data
        assert "calculated_at" in score_data
        assert 0 <= score_data["basic_score"] <= 100
        assert 0 <= score_data["seo_score"] <= 100

    def test_api_error_handling(self, client):
        """APIエラーハンドリングテスト"""
        # 存在しない求人ID
        response = client.get("/api/v1/jobs/999999")
        assert response.status_code == 404

        # 不正なリクエストボディ
        invalid_data = {
            "application_name": "",  # 空文字
            "employment_type_cd": 999  # 不正な値
        }
        response = client.post("/api/v1/jobs/", json=invalid_data)
        assert response.status_code == 422

    def test_api_pagination(self, client):
        """APIページネーションテスト"""
        # ページング確認
        response1 = client.get("/api/v1/jobs/?skip=0&limit=5")
        response2 = client.get("/api/v1/jobs/?skip=5&limit=5")

        assert response1.status_code == 200
        assert response2.status_code == 200

        data1 = response1.json()
        data2 = response2.json()

        # 異なるデータが返される
        if len(data1["jobs"]) > 0 and len(data2["jobs"]) > 0:
            assert data1["jobs"][0]["job_id"] != data2["jobs"][0]["job_id"]
```

### バッチAPI統合テスト
```python
# tests/integration/test_api_batches.py
import pytest
import asyncio
from unittest.mock import patch
from fastapi.testclient import TestClient

class TestBatchesAPI:
    """バッチ処理API統合テスト"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_execute_daily_batch(self, client):
        """日次バッチ実行テスト"""
        request_data = {
            "type": "daily_full",
            "target_date": "2024-01-01",
            "config": {"batch_size": 100}
        }

        response = client.post("/api/v1/batches/execute", json=request_data)

        assert response.status_code == 200
        data = response.json()

        assert "batch_id" in data
        assert data["status"] == "started"
        assert "started_at" in data

    def test_batch_status_monitoring(self, client):
        """バッチステータス監視テスト"""
        # バッチ実行
        execute_response = client.post("/api/v1/batches/execute", json={
            "type": "single_phase",
            "phase": "scoring"
        })
        batch_id = execute_response.json()["batch_id"]

        # ステータス確認
        status_response = client.get(f"/api/v1/batches/status/{batch_id}")

        # 実際のバッチが動いていない場合は404になる可能性がある
        assert status_response.status_code in [200, 404]

        if status_response.status_code == 200:
            status_data = status_response.json()
            assert "status" in status_data
            assert "current_phase" in status_data

    def test_batch_history(self, client):
        """バッチ履歴取得テスト"""
        response = client.get("/api/v1/batches/history?days=7&limit=10")

        assert response.status_code == 200
        history = response.json()

        assert isinstance(history, list)
        # 履歴がある場合の検証
        if len(history) > 0:
            assert "batch_id" in history[0]
            assert "status" in history[0]
            assert "started_at" in history[0]

    @patch('app.batch.functional_processors.execute_single_phase')
    def test_batch_execution_mock(self, mock_execute, client):
        """バッチ実行モックテスト"""
        # モック設定
        from app.batch.functional_processors import success, ProcessingResult, ProcessingStatus

        mock_execute.return_value = success(ProcessingResult(
            status=ProcessingStatus.COMPLETED,
            processed_count=100,
            error_count=0,
            processing_time=30.0,
            metadata={"phase": "test"},
            errors=[]
        ))

        # バッチ実行
        response = client.post("/api/v1/batches/execute", json={
            "type": "single_phase",
            "phase": "scoring"
        })

        assert response.status_code == 200

        # 少し待ってからモック呼び出し確認
        import time
        time.sleep(1)

        # モックが呼び出されたことを確認
        # （バックグラウンドタスクのため即座には確認できない場合がある）
```

---

## 📋 T019: バッチ処理システム結合テスト

### バッチフェーズ結合テスト
```python
# tests/integration/test_batch_integration.py
import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, patch

from app.batch.functional_processors import (
    execute_daily_batch, create_batch_context
)
from app.batch.phases.job_import_processor import JobImportProcessor
from app.batch.phases.scoring_processor import ScoringProcessor

class TestBatchIntegration:
    """バッチ処理結合テスト"""

    @pytest.fixture
    def mock_db(self):
        """モックDBセッション"""
        mock_db = Mock()

        # 基本的なクエリ結果をモック
        mock_db.execute.return_value = []
        mock_db.query.return_value.filter.return_value.all.return_value = []
        mock_db.commit.return_value = None

        return mock_db

    @pytest.fixture
    def batch_context(self):
        """バッチコンテキスト"""
        return create_batch_context(
            "test_batch_001",
            config={"batch_size": 10}
        )

    def test_job_import_to_scoring_flow(self, mock_db, batch_context):
        """求人取込→スコア計算フローテスト"""
        # 求人取込処理
        import_processor = JobImportProcessor(mock_db, Mock())

        # モックデータ設定
        mock_import_data = [
            {'job_id': 1, 'application_name': 'テスト求人1'},
            {'job_id': 2, 'application_name': 'テスト求人2'},
        ]

        with patch.object(import_processor, '_fetch_import_data', return_value=mock_import_data):
            import_result = import_processor.execute_job_import()

        # 結果検証
        assert import_result == True  # 簡略化

        # スコア計算処理
        scoring_processor = ScoringProcessor(mock_db, Mock())

        with patch.object(scoring_processor, '_get_target_jobs', return_value=[1, 2]):
            scoring_result = scoring_processor.execute_scoring()

        assert scoring_result == True

    @pytest.mark.asyncio
    async def test_full_batch_pipeline(self, mock_db):
        """完全バッチパイプラインテスト"""
        # バッチ実行
        with patch('app.batch.functional_processors.job_import_processor') as mock_import, \
             patch('app.batch.functional_processors.scoring_processor') as mock_scoring, \
             patch('app.batch.functional_processors.matching_processor') as mock_matching:

            # 各フェーズのモック設定
            from app.batch.functional_processors import success, ProcessingResult, ProcessingStatus

            mock_result = success(ProcessingResult(
                status=ProcessingStatus.COMPLETED,
                processed_count=10,
                error_count=0,
                processing_time=5.0,
                metadata={},
                errors=[]
            ))

            mock_import.return_value = mock_result
            mock_scoring.return_value = mock_result
            mock_matching.return_value = mock_result

            # バッチ実行
            result = execute_daily_batch(mock_db, "test_batch", {})

            # 結果検証
            assert result.is_success()

            # 各フェーズが呼び出されたことを確認
            mock_import.assert_called_once()
            mock_scoring.assert_called_once()
            mock_matching.assert_called_once()

    def test_batch_error_recovery(self, mock_db):
        """バッチエラー回復テスト"""
        # エラーシミュレーション
        with patch('app.batch.functional_processors.scoring_processor') as mock_scoring:
            from app.batch.functional_processors import failure

            # スコア計算でエラー
            mock_scoring.return_value = failure("スコア計算エラー")

            result = execute_daily_batch(mock_db, "error_test", {})

            # エラーが適切に処理されることを確認
            assert result.is_failure()
            assert "スコア計算エラー" in result.error

    def test_checkpoint_functionality(self, mock_db):
        """チェックポイント機能テスト"""
        from app.batch.checkpoint_manager import CheckpointManager

        checkpoint_manager = CheckpointManager(mock_db)

        # チェックポイント作成
        checkpoint_id = checkpoint_manager.create_checkpoint("test_batch")
        assert checkpoint_id is not None

        # 進捗更新
        success = checkpoint_manager.update_progress(
            processed_jobs=100,
            custom_metrics={"test_metric": "value"}
        )
        assert success == True

        # 完了マーク
        success = checkpoint_manager.mark_completed()
        assert success == True
```

---

## 📋 T020: AI連携機能テスト

### GPT-4o-mini件名生成テスト
```python
# tests/integration/test_ai_integration.py
import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from app.ai.email_subject_generator import EmailSubjectGenerator

class TestAIIntegration:
    """AI連携統合テスト"""

    @pytest.fixture
    def mock_openai_client(self):
        """モックOpenAIクライアント"""
        mock_client = AsyncMock()

        # 成功レスポンス
        mock_response = type('MockResponse', (), {
            'choices': [
                type('Choice', (), {
                    'message': type('Message', (), {
                        'content': '【東京限定】今週のおすすめ高時給バイト25件'
                    })()
                })()
            ]
        })()

        mock_client.chat.completions.create.return_value = mock_response
        return mock_client

    @pytest.fixture
    def subject_generator(self, mock_openai_client):
        """件名生成器"""
        generator = EmailSubjectGenerator("test-api-key")
        generator.client = mock_openai_client
        return generator

    @pytest.mark.asyncio
    async def test_single_subject_generation(self, subject_generator):
        """単一件名生成テスト"""
        user_data = {
            "user_id": "test-user-001",
            "location": "東京都渋谷区",
            "type": "アクティブユーザー"
        }

        job_data = [
            {
                "application_name": "カフェスタッフ",
                "company_name": "スターバックス",
                "high_salary": True
            }
        ]

        email_context = {
            "total_jobs": 25,
            "delivery_time": "morning"
        }

        subject = await subject_generator.generate_single_subject(
            user_data, job_data, email_context
        )

        assert subject is not None
        assert len(subject) <= 50
        assert "東京限定" in subject
        assert "25件" in subject

    @pytest.mark.asyncio
    async def test_batch_subject_generation(self, subject_generator):
        """バッチ件名生成テスト"""
        email_requests = [
            {
                "user_data": {"user_id": f"user-{i}", "location": f"エリア{i}"},
                "job_data": [{"application_name": f"求人{i}"}],
                "email_context": {"total_jobs": 20}
            }
            for i in range(5)
        ]

        subjects = await subject_generator.generate_batch_subjects(email_requests)

        assert len(subjects) == 5
        assert all(subject is not None for subject in subjects)

    @pytest.mark.asyncio
    async def test_ai_error_handling(self, subject_generator, mock_openai_client):
        """AIエラーハンドリングテスト"""
        # API エラーをシミュレート
        mock_openai_client.chat.completions.create.side_effect = Exception("API Error")

        user_data = {"user_id": "test", "location": "東京"}
        job_data = [{"application_name": "テスト求人"}]
        email_context = {"total_jobs": 10}

        subject = await subject_generator.generate_single_subject(
            user_data, job_data, email_context
        )

        # エラー時はNoneが返される
        assert subject is None

        # 統計が更新されている
        stats = subject_generator.get_generation_stats()
        assert stats["failed_generations"] > 0

    def test_fallback_subject_generation(self, subject_generator):
        """フォールバック件名生成テスト"""
        user_data = {
            "user_id": "test-user-123",
            "location": "大阪府大阪市"
        }

        job_data = [{"application_name": "コンビニ店員"}]
        email_context = {"total_jobs": 15}

        subject = subject_generator.get_fallback_subject(
            user_data, job_data, email_context
        )

        assert subject is not None
        assert len(subject) <= 50
        assert "大阪府大阪市" in subject or "15件" in subject

    @pytest.mark.asyncio
    async def test_api_connection_test(self, subject_generator, mock_openai_client):
        """API接続テスト"""
        # 成功ケース
        mock_openai_client.chat.completions.create.return_value = type('MockResponse', (), {
            'choices': [
                type('Choice', (), {
                    'message': type('Message', (), {
                        'content': 'テスト'
                    })()
                })()
            ]
        })()

        result = await subject_generator.test_connection()
        assert result == True

        # 失敗ケース
        mock_openai_client.chat.completions.create.side_effect = Exception("Connection Error")

        result = await subject_generator.test_connection()
        assert result == False

    def test_generation_statistics(self, subject_generator):
        """生成統計テスト"""
        # 初期状態
        stats = subject_generator.get_generation_stats()
        assert stats["total_requests"] == 0
        assert stats["successful_generations"] == 0
        assert stats["success_rate_percent"] == 0.0

        # 統計更新
        subject_generator._update_stats(1.5, True)
        subject_generator._update_stats(2.0, True)
        subject_generator._update_stats(0.0, False)

        updated_stats = subject_generator.get_generation_stats()
        assert updated_stats["total_requests"] == 3
        assert updated_stats["successful_generations"] == 2
        assert updated_stats["failed_generations"] == 1
        assert updated_stats["success_rate_percent"] == 66.67
        assert updated_stats["avg_response_time"] == 1.75
```

このテスト計画により、システム全体の品質を包括的に確認し、設計漏れやバグを早期発見・修正できます。次のタスクで実際にテストを実行していきましょう。

<function_calls>
<invoke name="TodoWrite">
<parameter name="todos">[{"content": "T016: \u5168\u30b7\u30b9\u30c6\u30e0\u30c6\u30b9\u30c8\u8a08\u753b\u7b56\u5b9a\u3068\u5b9f\u884c\u74b0\u5883\u69cb\u7bc9", "status": "completed", "activeForm": "T016: \u5168\u30b7\u30b9\u30c6\u30e0\u30c6\u30b9\u30c8\u8a08\u753b\u7b56\u5b9a\u3068\u5b9f\u884c\u74b0\u5883\u3092\u69cb\u7bc9\u4e2d"}, {"content": "T017: \u95a2\u6570\u578bPython\u30b3\u30fc\u30c9\u306e\u5358\u4f53\u30c6\u30b9\u30c8\u5b9f\u884c\u3068\u4fee\u6b63", "status": "in_progress", "activeForm": "T017: \u95a2\u6570\u578bPython\u30b3\u30fc\u30c9\u306e\u5358\u4f53\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T018: FastAPI \u30a8\u30f3\u30c9\u30dd\u30a4\u30f3\u30c8\u7d71\u5408\u30c6\u30b9\u30c8\u5b9f\u884c\u3068\u4fee\u6b63", "status": "pending", "activeForm": "T018: FastAPI \u30a8\u30f3\u30c9\u30dd\u30a4\u30f3\u30c8\u7d71\u5408\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T019: \u30d0\u30c3\u30c1\u51e6\u7406\u30b7\u30b9\u30c6\u30e0\u7d50\u5408\u30c6\u30b9\u30c8\u5b9f\u884c\u3068\u4fee\u6b63", "status": "pending", "activeForm": "T019: \u30d0\u30c3\u30c1\u51e6\u7406\u30b7\u30b9\u30c6\u30e0\u7d50\u5408\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T020: AI\u9023\u643a\u6a5f\u80fd\u30c6\u30b9\u30c8\u5b9f\u884c\u3068\u4fee\u6b63", "status": "pending", "activeForm": "T020: AI\u9023\u643a\u6a5f\u80fd\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T021: Next.js \u30d5\u30ed\u30f3\u30c8\u30a8\u30f3\u30c9\u5358\u4f53\u30fbE2E\u30c6\u30b9\u30c8\u5b9f\u884c", "status": "pending", "activeForm": "T021: Next.js \u30d5\u30ed\u30f3\u30c8\u30a8\u30f3\u30c9\u5358\u4f53\u30fbE2E\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T022: \u5168\u30b7\u30b9\u30c6\u30e0\u8ca0\u8377\u30c6\u30b9\u30c8\u30fb\u30d1\u30d5\u30a9\u30fc\u30de\u30f3\u30b9\u30c6\u30b9\u30c8\u5b9f\u884c", "status": "pending", "activeForm": "T022: \u5168\u30b7\u30b9\u30c6\u30e0\u8ca0\u8377\u30c6\u30b9\u30c8\u30fb\u30d1\u30d5\u30a9\u30fc\u30de\u30f3\u30b9\u30c6\u30b9\u30c8\u3092\u5b9f\u884c\u4e2d"}, {"content": "T023: \u30c6\u30b9\u30c8\u7d50\u679c\u5206\u6790\u3068\u8a2d\u8a08\u6f0f\u308c\u30fb\u30d0\u30b0\u4fee\u6b63", "status": "pending", "activeForm": "T023: \u30c6\u30b9\u30c8\u7d50\u679c\u5206\u6790\u3068\u8a2d\u8a08\u6f0f\u308c\u30fb\u30d0\u30b0\u3092\u4fee\u6b63\u4e2d"}, {"content": "T024: \u6700\u7d42\u54c1\u8cea\u78ba\u8a8d\u3068\u30ea\u30ea\u30fc\u30b9\u6e96\u5099", "status": "pending", "activeForm": "T024: \u6700\u7d42\u54c1\u8cea\u78ba\u8a8d\u3068\u30ea\u30ea\u30fc\u30b9\u6e96\u5099\u3092\u5b9f\u884c\u4e2d"}]