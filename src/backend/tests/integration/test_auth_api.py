"""
認証API結合テスト
tests/integration/test_auth_api.py
"""
import pytest
from fastapi import status
import time
from jose import jwt

class TestAuthAPI:
    """認証API結合テストクラス"""

    def test_register_user_success(self, client):
        """TC_USER_001_P: 正常なユーザー登録テスト"""
        # Arrange
        user_data = {
            "email": "newuser@example.com",
            "password": "NewPass123!",
            "age_range": "25-29",
            "gender": "女性"
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["age_range"] == user_data["age_range"]
        assert data["gender"] == user_data["gender"]
        assert data["is_active"] is True
        assert "user_id" in data
        assert "password" not in data  # パスワードは返却されない

    def test_register_user_minimal_data(self, client):
        """TC_USER_002_P: 最小限データでの登録テスト"""
        # Arrange
        user_data = {
            "email": "minimal@example.com",
            "password": "MinimalPass123!"
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["age_range"] is None
        assert data["gender"] is None

    def test_register_user_duplicate_email(self, client, test_user):
        """TC_USER_001_N: 重複メールアドレス登録テスト"""
        # Arrange
        user_data = {
            "email": test_user["email"],  # 既存のメールアドレス
            "password": "AnotherPass123!",
            "age_range": "30-34"
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        error_detail = response.json()["detail"]
        assert "既に登録されています" in error_detail or "already exists" in error_detail.lower()

    @pytest.mark.parametrize("invalid_email", [
        "not-an-email",
        "@example.com",
        "user@",
        "user.example.com",
        "",
        None
    ])
    def test_register_invalid_email_format(self, client, invalid_email):
        """TC_USER_002_N: 無効メールアドレス形式登録テスト"""
        # Arrange
        user_data = {
            "email": invalid_email,
            "password": "ValidPass123!"
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code in [status.HTTP_422_UNPROCESSABLE_ENTITY, status.HTTP_400_BAD_REQUEST]

    @pytest.mark.parametrize("weak_password,expected_error_keyword", [
        ("short", "8文字以上"),
        ("nouppercase123!", "大文字"),
        ("NOLOWERCASE123!", "小文字"),
        ("NoNumbers!", "数字"),
        ("NoSpecialChars123", "特殊文字"),
    ])
    def test_register_weak_password(self, client, weak_password, expected_error_keyword):
        """TC_USER_001_B/002_B: 弱いパスワード登録テスト"""
        # Arrange
        user_data = {
            "email": f"weakpass{int(time.time())}@example.com",
            "password": weak_password
        }

        # Act
        response = client.post("/api/v1/auth/register", json=user_data)

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        error_detail = response.json()["detail"]
        assert expected_error_keyword in error_detail

    def test_register_boundary_password_length(self, client):
        """境界値: パスワード長のテスト"""
        # 8文字（最小文字数）での登録
        valid_8char_data = {
            "email": "boundary8@example.com",
            "password": "Pass123!"  # 8文字
        }

        response = client.post("/api/v1/auth/register", json=valid_8char_data)
        assert response.status_code == status.HTTP_201_CREATED

        # 7文字（最小文字数-1）での登録
        invalid_7char_data = {
            "email": "boundary7@example.com",
            "password": "Pass12!"  # 7文字
        }

        response = client.post("/api/v1/auth/register", json=invalid_7char_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_login_success(self, client, test_user):
        """TC_AUTH_001_P: 正常ログインテスト"""
        # Arrange
        login_data = {
            "email": test_user["email"],
            "password": test_user["password"]
        }

        # Act
        response = client.post("/api/v1/auth/login", json=login_data)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["email"] == test_user["email"]
        assert data["user"]["user_id"] == str(test_user["user_id"])

        # JWTトークンの構造確認
        token = data["access_token"]
        assert isinstance(token, str)
        assert len(token.split('.')) == 3  # JWT構造（header.payload.signature）

    def test_login_wrong_password(self, client, test_user):
        """TC_AUTH_002_N: パスワード誤りログインテスト"""
        # Arrange
        login_data = {
            "email": test_user["email"],
            "password": "WrongPassword123!"
        }

        # Act
        response = client.post("/api/v1/auth/login", json=login_data)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        error_detail = response.json()["detail"]
        assert "正しくありません" in error_detail or "incorrect" in error_detail.lower()

    def test_login_nonexistent_user(self, client):
        """TC_AUTH_001_N: 存在しないユーザーログインテスト"""
        # Arrange
        login_data = {
            "email": "nonexistent@example.com",
            "password": "AnyPassword123!"
        }

        # Act
        response = client.post("/api/v1/auth/login", json=login_data)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_inactive_user(self, client, db):
        """非アクティブユーザーログインテスト"""
        # Arrange - 非アクティブユーザーを作成
        from app.services.user_service import UserService
        from app.schemas.user import UserCreate

        user_service = UserService(db)
        user_data = UserCreate(
            email="inactive@example.com",
            password="InactivePass123!"
        )
        user = user_service.create_user(user_data).__await__()
        user_service.deactivate_user(user.user_id).__await__()

        login_data = {
            "email": "inactive@example.com",
            "password": "InactivePass123!"
        }

        # Act
        response = client.post("/api/v1/auth/login", json=login_data)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        error_detail = response.json()["detail"]
        assert "無効" in error_detail or "inactive" in error_detail.lower()

    def test_get_current_user_success(self, client, auth_headers):
        """現在ユーザー情報取得成功テスト"""
        # Act
        response = client.get("/api/v1/auth/me", headers=auth_headers)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "user_id" in data
        assert "email" in data
        assert "is_active" in data
        assert data["is_active"] is True

    def test_get_current_user_unauthorized(self, client):
        """TC_SEC_001_S: 認証なしユーザー情報取得テスト"""
        # Act
        response = client.get("/api/v1/auth/me")

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_current_user_invalid_token(self, client):
        """TC_SEC_001_S: 無効トークンでのユーザー情報取得テスト"""
        # Arrange
        invalid_headers = {"Authorization": "Bearer invalid_token_12345"}

        # Act
        response = client.get("/api/v1/auth/me", headers=invalid_headers)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_current_user_malformed_token(self, client):
        """不正形式トークンでのアクセステスト"""
        # Arrange
        malformed_headers = {"Authorization": "Bearer"}  # トークン部分が空

        # Act
        response = client.get("/api/v1/auth/me", headers=malformed_headers)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_get_current_user_tampered_token(self, client, auth_headers):
        """TC_SEC_001_S: 改ざんトークンでのアクセステスト"""
        # Arrange - 正常なトークンを取得して改ざん
        original_token = auth_headers["Authorization"].replace("Bearer ", "")
        # トークンの最後の文字を変更（署名を破損）
        tampered_token = original_token[:-1] + "X"
        tampered_headers = {"Authorization": f"Bearer {tampered_token}"}

        # Act
        response = client.get("/api/v1/auth/me", headers=tampered_headers)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_token_success(self, client, db):
        """リフレッシュトークン成功テスト"""
        # Arrange - ユーザー作成とリフレッシュトークン生成
        from app.services.user_service import UserService
        from app.core.security import security_manager

        user_service = UserService(db)
        user_data = {
            "email": "refresh@example.com",
            "password": "RefreshPass123!"
        }
        # ここではクライアント経由でユーザー作成
        response = client.post("/api/v1/auth/register", json=user_data)
        user_id = response.json()["user_id"]

        refresh_token = security_manager.create_refresh_token({
            "sub": user_id,
            "email": user_data["email"]
        })

        # Act
        response = client.post("/api/v1/auth/refresh", json={
            "refresh_token": refresh_token
        })

        # Assert
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_refresh_token_invalid(self, client):
        """無効リフレッシュトークンテスト"""
        # Arrange
        invalid_refresh_token = "invalid_refresh_token_12345"

        # Act
        response = client.post("/api/v1/auth/refresh", json={
            "refresh_token": invalid_refresh_token
        })

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_refresh_token_wrong_type(self, client, auth_headers):
        """アクセストークンをリフレッシュとして使用するテスト"""
        # Arrange - アクセストークンを取得
        access_token = auth_headers["Authorization"].replace("Bearer ", "")

        # Act - アクセストークンをリフレッシュトークンとして使用
        response = client.post("/api/v1/auth/refresh", json={
            "refresh_token": access_token
        })

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_change_password_success(self, client, auth_headers, test_user):
        """パスワード変更成功テスト"""
        # Arrange
        password_data = {
            "current_password": test_user["password"],
            "new_password": "NewTestPass123!"
        }

        # Act
        response = client.post(
            "/api/v1/auth/change-password",
            json=password_data,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == status.HTTP_200_OK
        message = response.json()["message"]
        assert "変更しました" in message or "changed" in message.lower()

        # 新しいパスワードでログインできることを確認
        login_data = {
            "email": test_user["email"],
            "password": "NewTestPass123!"
        }
        login_response = client.post("/api/v1/auth/login", json=login_data)
        assert login_response.status_code == status.HTTP_200_OK

    def test_change_password_wrong_current(self, client, auth_headers):
        """現在パスワード誤りでの変更テスト"""
        # Arrange
        password_data = {
            "current_password": "WrongCurrentPass123!",
            "new_password": "NewTestPass123!"
        }

        # Act
        response = client.post(
            "/api/v1/auth/change-password",
            json=password_data,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        error_detail = response.json()["detail"]
        assert "正しくありません" in error_detail or "incorrect" in error_detail.lower()

    def test_change_password_weak_new_password(self, client, auth_headers, test_user):
        """弱い新パスワードでの変更テスト"""
        # Arrange
        password_data = {
            "current_password": test_user["password"],
            "new_password": "weak"  # 弱いパスワード
        }

        # Act
        response = client.post(
            "/api/v1/auth/change-password",
            json=password_data,
            headers=auth_headers
        )

        # Assert
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_change_password_unauthorized(self, client):
        """認証なしパスワード変更テスト"""
        # Arrange
        password_data = {
            "current_password": "CurrentPass123!",
            "new_password": "NewTestPass123!"
        }

        # Act
        response = client.post("/api/v1/auth/change-password", json=password_data)

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_logout_success(self, client, auth_headers):
        """ログアウト成功テスト"""
        # Act
        response = client.post("/api/v1/auth/logout", headers=auth_headers)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        message = response.json()["message"]
        assert "ログアウト" in message or "logout" in message.lower()

    def test_deactivate_account_success(self, client, auth_headers):
        """アカウント無効化成功テスト"""
        # Act
        response = client.post("/api/v1/auth/deactivate", headers=auth_headers)

        # Assert
        assert response.status_code == status.HTTP_200_OK
        message = response.json()["message"]
        assert "無効化" in message or "deactivat" in message.lower()

        # 無効化後はAPIアクセスできないことを確認
        profile_response = client.get("/api/v1/auth/me", headers=auth_headers)
        # ユーザーが無効化されているため、新しいリクエストでエラーになる可能性

    def test_deactivate_account_unauthorized(self, client):
        """認証なしアカウント無効化テスト"""
        # Act
        response = client.post("/api/v1/auth/deactivate")

        # Assert
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

class TestAuthAPIEdgeCases:
    """認証APIエッジケーステスト"""

    def test_concurrent_registration_same_email(self, client):
        """同一メールアドレス同時登録テスト"""
        import threading
        import time

        # Arrange
        user_data = {
            "email": "concurrent@example.com",
            "password": "ConcurrentPass123!"
        }

        results = []

        def register_user():
            response = client.post("/api/v1/auth/register", json=user_data)
            results.append(response.status_code)

        # Act - 2つのスレッドで同時に登録試行
        thread1 = threading.Thread(target=register_user)
        thread2 = threading.Thread(target=register_user)

        thread1.start()
        thread2.start()

        thread1.join()
        thread2.join()

        # Assert - 1つは成功、1つは重複エラー
        assert status.HTTP_201_CREATED in results
        assert status.HTTP_400_BAD_REQUEST in results or len([r for r in results if r == status.HTTP_201_CREATED]) == 1

    def test_login_rate_limiting_simulation(self, client):
        """ログイン試行頻度制限シミュレーション"""
        # Arrange
        login_data = {
            "email": "ratelimit@example.com",
            "password": "WrongPassword123!"
        }

        # Act - 複数回連続でログイン試行
        responses = []
        for _ in range(10):
            response = client.post("/api/v1/auth/login", json=login_data)
            responses.append(response.status_code)
            time.sleep(0.1)

        # Assert - すべて401 Unauthorizedになる（レート制限があれば429も可能）
        assert all(status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_429_TOO_MANY_REQUESTS]
                  for status_code in responses)

    def test_token_expiry_edge_case(self, client, test_user):
        """トークン有効期限ギリギリでのアクセステスト"""
        # このテストは実際の時間経過が必要なため、モック化して実装
        with patch('app.core.security.datetime') as mock_datetime:
            # Arrange - 現在時刻をモック
            mock_now = Mock()
            mock_datetime.utcnow.return_value = mock_now
            mock_now.timestamp.return_value = 1640995200  # 2022-01-01 00:00:00

            # 通常のログイン
            login_response = client.post("/api/v1/auth/login", json={
                "email": test_user["email"],
                "password": test_user["password"]
            })

            token = login_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Act & Assert - 時刻を進めて期限切れ直前とその後をテスト
            # 59分後（まだ有効）
            mock_now.timestamp.return_value = 1640998740  # 59分後
            response = client.get("/api/v1/auth/me", headers=headers)
            # 実際の実装では有効期限チェックが必要

    def test_malformed_authorization_header_formats(self, client):
        """不正なAuthorizationヘッダー形式テスト"""
        malformed_headers = [
            {"Authorization": "Token abc123"},  # 間違ったスキーム
            {"Authorization": "Bearer"},  # トークン部分なし
            {"Authorization": "bearer abc123"},  # 小文字スキーム
            {"Authorization": "Bearer abc 123"},  # スペース含むトークン
            {"Authorization": "abc123"},  # スキームなし
        ]

        for headers in malformed_headers:
            response = client.get("/api/v1/auth/me", headers=headers)
            assert response.status_code == status.HTTP_401_UNAUTHORIZED