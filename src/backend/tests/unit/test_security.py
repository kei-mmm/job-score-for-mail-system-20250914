"""
セキュリティ機能単体テスト
tests/unit/test_security.py
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, Mock
from jose import jwt, JWTError

from app.core.security import SecurityManager, PermissionManager, SecurityUtils
from app.core.config import settings

class TestSecurityManager:
    """セキュリティマネージャーテストクラス"""

    @pytest.fixture
    def security_manager(self):
        """セキュリティマネージャーインスタンス"""
        return SecurityManager()

    def test_create_access_token_default_expiry(self, security_manager):
        """デフォルト有効期限でのアクセストークン生成テスト"""
        # Arrange
        data = {"sub": "test-user-id", "email": "test@example.com", "role": "user"}

        # Act
        token = security_manager.create_access_token(data)

        # Assert
        assert isinstance(token, str)
        assert len(token) > 0

        # トークンをデコードして内容確認
        decoded = jwt.decode(token, security_manager.secret_key, algorithms=[security_manager.algorithm])
        assert decoded["sub"] == "test-user-id"
        assert decoded["email"] == "test@example.com"
        assert decoded["role"] == "user"
        assert decoded["type"] == "access"
        assert "exp" in decoded
        assert "iat" in decoded

    def test_create_access_token_custom_expiry(self, security_manager):
        """カスタム有効期限でのアクセストークン生成テスト"""
        # Arrange
        data = {"sub": "test-user-id"}
        custom_expires = timedelta(minutes=30)

        # Act
        token = security_manager.create_access_token(data, expires_delta=custom_expires)

        # Assert
        decoded = jwt.decode(token, security_manager.secret_key, algorithms=[security_manager.algorithm])
        exp_time = datetime.fromtimestamp(decoded["exp"])
        iat_time = datetime.fromtimestamp(decoded["iat"])
        actual_duration = exp_time - iat_time

        # 30分の有効期限が設定されていることを確認（誤差±1分許容）
        assert abs(actual_duration.total_seconds() - 1800) < 60

    def test_create_refresh_token(self, security_manager):
        """リフレッシュトークン生成テスト"""
        # Arrange
        data = {"sub": "test-user-id", "email": "test@example.com"}

        # Act
        token = security_manager.create_refresh_token(data)

        # Assert
        assert isinstance(token, str)
        assert len(token) > 0

        decoded = jwt.decode(token, security_manager.secret_key, algorithms=[security_manager.algorithm])
        assert decoded["sub"] == "test-user-id"
        assert decoded["email"] == "test@example.com"
        assert decoded["type"] == "refresh"

        # リフレッシュトークンの有効期限確認（7日）
        exp_time = datetime.fromtimestamp(decoded["exp"])
        iat_time = datetime.fromtimestamp(decoded["iat"])
        duration = exp_time - iat_time
        expected_duration = timedelta(days=7)
        assert abs(duration.total_seconds() - expected_duration.total_seconds()) < 3600  # 1時間の誤差許容

    def test_verify_token_success(self, security_manager):
        """トークン検証成功テスト"""
        # Arrange
        data = {"sub": "test-user-id", "email": "test@example.com", "role": "user"}
        token = security_manager.create_access_token(data)

        # Act
        payload = security_manager.verify_token(token)

        # Assert
        assert payload["sub"] == "test-user-id"
        assert payload["email"] == "test@example.com"
        assert payload["role"] == "user"
        assert payload["type"] == "access"

    def test_verify_token_invalid_signature(self, security_manager):
        """無効な署名のトークン検証テスト"""
        # Arrange
        data = {"sub": "test-user-id", "type": "access"}
        # 異なる秘密鍵で署名
        invalid_token = jwt.encode(data, "wrong-secret", algorithm="HS256")

        # Act & Assert
        with pytest.raises(Exception):  # HTTPExceptionまたはJWTError
            security_manager.verify_token(invalid_token)

    def test_verify_token_expired(self, security_manager):
        """期限切れトークン検証テスト"""
        # Arrange - 既に期限切れのトークンを作成
        expired_time = datetime.utcnow() - timedelta(hours=1)
        data = {
            "sub": "test-user-id",
            "exp": expired_time,
            "iat": datetime.utcnow() - timedelta(hours=2),
            "type": "access"
        }
        expired_token = jwt.encode(data, security_manager.secret_key, algorithm=security_manager.algorithm)

        # Act & Assert
        with pytest.raises(Exception):
            security_manager.verify_token(expired_token)

    def test_verify_token_wrong_type(self, security_manager):
        """間違ったトークンタイプの検証テスト"""
        # Arrange - refreshトークンをaccessとして検証
        data = {"sub": "test-user-id"}
        refresh_token = security_manager.create_refresh_token(data)

        # Act & Assert
        with pytest.raises(Exception):
            security_manager.verify_token(refresh_token)

    def test_verify_refresh_token_success(self, security_manager):
        """リフレッシュトークン検証成功テスト"""
        # Arrange
        data = {"sub": "test-user-id", "email": "test@example.com"}
        token = security_manager.create_refresh_token(data)

        # Act
        payload = security_manager.verify_refresh_token(token)

        # Assert
        assert payload["sub"] == "test-user-id"
        assert payload["email"] == "test@example.com"
        assert payload["type"] == "refresh"

    def test_verify_refresh_token_wrong_type(self, security_manager):
        """アクセストークンをリフレッシュとして検証するテスト"""
        # Arrange
        data = {"sub": "test-user-id"}
        access_token = security_manager.create_access_token(data)

        # Act & Assert
        with pytest.raises(Exception):
            security_manager.verify_refresh_token(access_token)

    def test_hash_password(self):
        """パスワードハッシュ化テスト"""
        # Arrange
        password = "TestPassword123!"

        # Act
        hashed = SecurityManager.hash_password(password)

        # Assert
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert hashed != password  # 元のパスワードとは異なる
        assert hashed.startswith("$2b$")  # bcryptハッシュの形式

    def test_verify_password_correct(self):
        """正しいパスワード検証テスト"""
        # Arrange
        password = "TestPassword123!"
        hashed = SecurityManager.hash_password(password)

        # Act
        result = SecurityManager.verify_password(password, hashed)

        # Assert
        assert result is True

    def test_verify_password_incorrect(self):
        """間違ったパスワード検証テスト"""
        # Arrange
        correct_password = "TestPassword123!"
        wrong_password = "WrongPassword123!"
        hashed = SecurityManager.hash_password(correct_password)

        # Act
        result = SecurityManager.verify_password(wrong_password, hashed)

        # Assert
        assert result is False

class TestPermissionManager:
    """権限管理テストクラス"""

    def test_get_user_permissions_user_role(self):
        """一般ユーザー権限取得テスト"""
        # Act
        permissions = PermissionManager.get_user_permissions("user")

        # Assert
        expected_permissions = [
            'read:profile',
            'update:profile',
            'read:jobs',
            'create:application',
            'read:recommendations'
        ]
        assert permissions == expected_permissions

    def test_get_user_permissions_admin_role(self):
        """管理者権限取得テスト"""
        # Act
        permissions = PermissionManager.get_user_permissions("admin")

        # Assert
        admin_permissions = [
            'read:all_users',
            'update:all_users',
            'read:system_stats',
            'manage:batch_jobs',
            'read:all_jobs',
            'create:jobs',
            'update:jobs',
            'delete:jobs'
        ]
        user_permissions = [
            'read:profile',
            'update:profile',
            'read:jobs',
            'create:application',
            'read:recommendations'
        ]

        # 管理者は管理者権限 + ユーザー権限を持つ
        expected_permissions = admin_permissions + user_permissions
        assert set(permissions) == set(expected_permissions)

    def test_get_user_permissions_unknown_role(self):
        """未知のロール権限取得テスト"""
        # Act
        permissions = PermissionManager.get_user_permissions("unknown_role")

        # Assert
        assert permissions == []

    def test_check_permission_has_permission(self):
        """権限チェック成功テスト"""
        # Arrange
        user_permissions = ['read:jobs', 'create:application']
        required_permission = 'read:jobs'

        # Act
        result = PermissionManager.check_permission(user_permissions, required_permission)

        # Assert
        assert result is True

    def test_check_permission_no_permission(self):
        """権限チェック失敗テスト"""
        # Arrange
        user_permissions = ['read:jobs', 'create:application']
        required_permission = 'delete:jobs'

        # Act
        result = PermissionManager.check_permission(user_permissions, required_permission)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_require_permission_decorator_success(self):
        """権限要求デコレータ成功テスト"""
        # Arrange
        mock_current_user = Mock()
        mock_current_user.role = "admin"

        @PermissionManager.require_permission('read:all_users')
        async def protected_function(current_user=None):
            return "success"

        # Act
        result = await protected_function(current_user=mock_current_user)

        # Assert
        assert result == "success"

    @pytest.mark.asyncio
    async def test_require_permission_decorator_no_user(self):
        """権限要求デコレータ - ユーザー未認証テスト"""
        # Arrange
        @PermissionManager.require_permission('read:all_users')
        async def protected_function(current_user=None):
            return "success"

        # Act & Assert
        with pytest.raises(Exception):  # HTTPException
            await protected_function(current_user=None)

    @pytest.mark.asyncio
    async def test_require_permission_decorator_insufficient_permission(self):
        """権限要求デコレータ - 権限不足テスト"""
        # Arrange
        mock_current_user = Mock()
        mock_current_user.role = "user"  # 管理者権限を持たない

        @PermissionManager.require_permission('delete:jobs')
        async def protected_function(current_user=None):
            return "success"

        # Act & Assert
        with pytest.raises(Exception):  # HTTPException
            await protected_function(current_user=mock_current_user)

class TestSecurityUtils:
    """セキュリティユーティリティテストクラス"""

    def test_mask_sensitive_data_default_fields(self):
        """デフォルト機密項目マスキングテスト"""
        # Arrange
        data = {
            "username": "testuser",
            "password": "secret123",
            "email": "test@example.com",
            "api_key": "abc123def456"
        }

        # Act
        masked_data = SecurityUtils.mask_sensitive_data(data)

        # Assert
        assert masked_data["username"] == "testuser"  # 非機密項目はそのまま
        assert masked_data["password"] == "********"  # 機密項目はマスク
        assert masked_data["email"] == "test@example.com"  # 非機密項目はそのまま
        assert masked_data["api_key"] == "********"  # keyを含むのでマスク

    def test_mask_sensitive_data_custom_fields(self):
        """カスタム機密項目マスキングテスト"""
        # Arrange
        data = {
            "public_info": "public",
            "private_info": "private",
            "secret_data": "secret"
        }
        custom_fields = ["private_info", "secret_data"]

        # Act
        masked_data = SecurityUtils.mask_sensitive_data(data, custom_fields)

        # Assert
        assert masked_data["public_info"] == "public"
        assert masked_data["private_info"] == "********"
        assert masked_data["secret_data"] == "********"

    def test_generate_api_key(self):
        """APIキー生成テスト"""
        # Act
        api_key1 = SecurityUtils.generate_api_key()
        api_key2 = SecurityUtils.generate_api_key()

        # Assert
        assert isinstance(api_key1, str)
        assert isinstance(api_key2, str)
        assert len(api_key1) > 0
        assert len(api_key2) > 0
        assert api_key1 != api_key2  # 異なるキーが生成される

    @pytest.mark.parametrize("password,expected_strength,expected_valid", [
        ("Str0ng!Pass", "very_strong", True),
        ("Good1Pass!", "strong", True),
        ("Fair1!", "good", True),
        ("weak1!", "fair", False),  # 大文字なし
        ("SHORT!", "weak", False),  # 短すぎる
        ("bad", "very_weak", False),  # 複数の要件未満
    ])
    def test_validate_password_strength(self, password, expected_strength, expected_valid):
        """パスワード強度検証テスト"""
        # Act
        result = SecurityUtils.validate_password_strength(password)

        # Assert
        assert result["strength"] == expected_strength
        assert result["is_valid"] == expected_valid
        assert isinstance(result["score"], int)
        assert 0 <= result["score"] <= 5
        assert result["max_score"] == 5
        assert isinstance(result["errors"], list)

        if expected_valid:
            assert len(result["errors"]) == 0
        else:
            assert len(result["errors"]) > 0

    def test_validate_password_strength_detailed_checks(self):
        """パスワード強度詳細チェックテスト"""
        test_cases = [
            {
                "password": "short",
                "expected_errors": ["パスワードは8文字以上である必要があります", "大文字を含める必要があります", "数字を含める必要があります", "特殊文字を含める必要があります"]
            },
            {
                "password": "nouppercase123!",
                "expected_errors": ["大文字を含める必要があります"]
            },
            {
                "password": "NOLOWERCASE123!",
                "expected_errors": ["小文字を含める必要があります"]
            },
            {
                "password": "NoNumbers!",
                "expected_errors": ["数字を含める必要があります"]
            },
            {
                "password": "NoSpecialChars123",
                "expected_errors": ["特殊文字を含める必要があります"]
            }
        ]

        for test_case in test_cases:
            result = SecurityUtils.validate_password_strength(test_case["password"])

            for expected_error in test_case["expected_errors"]:
                assert expected_error in result["errors"]

    def test_validate_password_strength_perfect_password(self):
        """完璧なパスワード強度テスト"""
        # Arrange
        perfect_password = "PerfectPassword123!@#"

        # Act
        result = SecurityUtils.validate_password_strength(perfect_password)

        # Assert
        assert result["strength"] == "very_strong"
        assert result["score"] == 5
        assert result["is_valid"] is True
        assert len(result["errors"]) == 0