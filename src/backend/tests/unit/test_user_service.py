"""
ユーザーサービス単体テスト
tests/unit/test_user_service.py
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from uuid import uuid4
from datetime import datetime

from app.services.user_service import UserService
from app.schemas.user import UserCreate, UserUpdate, UserActionCreate
from app.models.user import Users, UserProfiles, UserActions

class TestUserService:
    """ユーザーサービステストクラス"""

    @pytest.fixture
    def user_service(self, db):
        """ユーザーサービスインスタンス"""
        return UserService(db)

    @pytest.mark.asyncio
    async def test_create_user_success(self, user_service):
        """TC_USER_001_P: 正常なユーザー作成テスト"""
        # Arrange
        user_data = UserCreate(
            email="newuser@example.com",
            password="TestPass123!",
            age_range="20-24",
            gender="男性"
        )

        # Act
        user = await user_service.create_user(user_data)

        # Assert
        assert user.email == user_data.email
        assert user.age_range == user_data.age_range
        assert user.gender == user_data.gender
        assert user.is_active is True
        assert user.user_id is not None
        assert isinstance(user.user_id, type(uuid4()))

    @pytest.mark.asyncio
    async def test_create_user_minimal_data(self, user_service):
        """TC_USER_002_P: 必須項目のみでのユーザー作成"""
        # Arrange
        user_data = UserCreate(
            email="minimal@example.com",
            password="MinimalPass123!"
            # age_range, genderは未設定
        )

        # Act
        user = await user_service.create_user(user_data)

        # Assert
        assert user.email == user_data.email
        assert user.age_range is None
        assert user.gender is None
        assert user.is_active is True

    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(self, user_service, test_user_data):
        """TC_USER_001_N: 重複メールアドレスでのユーザー作成テスト"""
        # Arrange - 既存ユーザーを作成
        await user_service.create_user(test_user_data)

        # Act & Assert - 同じメールアドレスで作成試行
        with pytest.raises(Exception) as exc_info:
            await user_service.create_user(test_user_data)

        assert "既に登録されています" in str(exc_info.value) or "UNIQUE constraint failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_user_by_email_success(self, user_service, test_user_data):
        """メールアドレスでのユーザー取得成功テスト"""
        # Arrange
        created_user = await user_service.create_user(test_user_data)

        # Act
        found_user = await user_service.get_user_by_email(test_user_data.email)

        # Assert
        assert found_user is not None
        assert found_user.user_id == created_user.user_id
        assert found_user.email == test_user_data.email

    @pytest.mark.asyncio
    async def test_get_user_by_email_not_found(self, user_service):
        """存在しないメールアドレスでの取得テスト"""
        # Act
        found_user = await user_service.get_user_by_email("nonexistent@example.com")

        # Assert
        assert found_user is None

    @pytest.mark.asyncio
    async def test_authenticate_user_success(self, user_service, test_user_data):
        """TC_AUTH_001_P: ユーザー認証成功テスト"""
        # Arrange
        created_user = await user_service.create_user(test_user_data)

        # Act
        authenticated_user = await user_service.authenticate_user(
            test_user_data.email,
            test_user_data.password
        )

        # Assert
        assert authenticated_user is not None
        assert authenticated_user.user_id == created_user.user_id
        assert authenticated_user.email == test_user_data.email

    @pytest.mark.asyncio
    async def test_authenticate_user_wrong_password(self, user_service, test_user_data):
        """TC_AUTH_002_N: パスワード誤りでの認証テスト"""
        # Arrange
        await user_service.create_user(test_user_data)

        # Act
        authenticated_user = await user_service.authenticate_user(
            test_user_data.email,
            "WrongPassword123!"
        )

        # Assert
        assert authenticated_user is None

    @pytest.mark.asyncio
    async def test_authenticate_user_nonexistent(self, user_service):
        """TC_AUTH_001_N: 存在しないユーザーでの認証テスト"""
        # Act
        authenticated_user = await user_service.authenticate_user(
            "nonexistent@example.com",
            "AnyPassword123!"
        )

        # Assert
        assert authenticated_user is None

    @pytest.mark.asyncio
    async def test_update_user_success(self, user_service, test_user_data):
        """ユーザー情報更新成功テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)
        update_data = UserUpdate(
            age_range="25-29",
            gender="女性"
        )

        # Act
        updated_user = await user_service.update_user(user.user_id, update_data)

        # Assert
        assert updated_user is not None
        assert updated_user.age_range == "25-29"
        assert updated_user.gender == "女性"
        assert updated_user.email == test_user_data.email  # 変更されない項目

    @pytest.mark.asyncio
    async def test_update_user_not_found(self, user_service):
        """存在しないユーザーの更新テスト"""
        # Arrange
        non_existent_id = uuid4()
        update_data = UserUpdate(age_range="25-29")

        # Act
        result = await user_service.update_user(non_existent_id, update_data)

        # Assert
        assert result is None

    @pytest.mark.asyncio
    async def test_deactivate_user_success(self, user_service, test_user_data):
        """ユーザー無効化成功テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)
        assert user.is_active is True

        # Act
        result = await user_service.deactivate_user(user.user_id)

        # Assert
        assert result is True
        updated_user = await user_service.get_user_by_id(user.user_id)
        assert updated_user.is_active is False

    @pytest.mark.asyncio
    async def test_deactivate_user_not_found(self, user_service):
        """存在しないユーザーの無効化テスト"""
        # Arrange
        non_existent_id = uuid4()

        # Act
        result = await user_service.deactivate_user(non_existent_id)

        # Assert
        assert result is False

    @pytest.mark.asyncio
    async def test_record_user_action_success(self, user_service, test_user_data):
        """ユーザーアクション記録成功テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)
        action_data = UserActionCreate(
            job_id=12345,
            action_type="applied",
            source_type="direct",
            context={"device": "mobile", "session_id": "sess_123"}
        )

        # Act
        action = await user_service.record_user_action(user.user_id, action_data)

        # Assert
        assert action.user_id == user.user_id
        assert action.job_id == action_data.job_id
        assert action.action_type == action_data.action_type
        assert action.source_type == action_data.source_type
        assert action.context == action_data.context
        assert action.action_id is not None

    @pytest.mark.parametrize("action_type,expected_profile_update", [
        ("applied", True),
        ("click", False),
        ("open", False),
    ])
    @pytest.mark.asyncio
    async def test_action_triggers_profile_update(
        self,
        user_service,
        test_user_data,
        action_type,
        expected_profile_update
    ):
        """アクションタイプによるプロファイル更新テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)
        profile_before = await user_service.get_user_profile(user.user_id)
        initial_applications = profile_before.total_applications if profile_before else 0

        action_data = UserActionCreate(
            job_id=12345,
            action_type=action_type,
            source_type="direct"
        )

        # Act
        await user_service.record_user_action(user.user_id, action_data)

        # Assert
        profile_after = await user_service.get_user_profile(user.user_id)
        if expected_profile_update:
            assert profile_after.total_applications == initial_applications + 1
            assert profile_after.last_application_at is not None
            if initial_applications == 0:
                assert profile_after.first_application_at is not None
        else:
            if profile_before:
                assert profile_after.total_applications == initial_applications

    @pytest.mark.asyncio
    async def test_get_user_actions_success(self, user_service, test_user_data):
        """ユーザーアクション履歴取得テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)

        # 複数のアクションを記録
        actions_data = [
            UserActionCreate(job_id=1, action_type="open", source_type="email"),
            UserActionCreate(job_id=2, action_type="click", source_type="direct"),
            UserActionCreate(job_id=3, action_type="applied", source_type="direct"),
        ]

        for action_data in actions_data:
            await user_service.record_user_action(user.user_id, action_data)

        # Act
        actions = await user_service.get_user_actions(user.user_id)

        # Assert
        assert len(actions) == 3
        assert all(action.user_id == user.user_id for action in actions)

    @pytest.mark.asyncio
    async def test_get_user_actions_filtered_by_type(self, user_service, test_user_data):
        """アクションタイプでフィルタしたアクション取得テスト"""
        # Arrange
        user = await user_service.create_user(test_user_data)

        actions_data = [
            UserActionCreate(job_id=1, action_type="open", source_type="email"),
            UserActionCreate(job_id=2, action_type="applied", source_type="direct"),
            UserActionCreate(job_id=3, action_type="applied", source_type="email"),
        ]

        for action_data in actions_data:
            await user_service.record_user_action(user.user_id, action_data)

        # Act
        applied_actions = await user_service.get_user_actions(
            user.user_id,
            action_type="applied"
        )

        # Assert
        assert len(applied_actions) == 2
        assert all(action.action_type == "applied" for action in applied_actions)

    @pytest.mark.asyncio
    async def test_get_users_count(self, user_service, test_user_data):
        """アクティブユーザー総数取得テスト"""
        # Arrange - 複数ユーザーを作成
        users_data = [
            UserCreate(email="user1@example.com", password="Pass123!"),
            UserCreate(email="user2@example.com", password="Pass123!"),
            UserCreate(email="user3@example.com", password="Pass123!"),
        ]

        for user_data in users_data:
            await user_service.create_user(user_data)

        # Act
        count = await user_service.get_users_count()

        # Assert
        assert count == 3

    @pytest.mark.asyncio
    async def test_get_users_count_excludes_inactive(self, user_service):
        """非アクティブユーザーを除外した総数取得テスト"""
        # Arrange
        active_user = await user_service.create_user(
            UserCreate(email="active@example.com", password="Pass123!")
        )
        inactive_user = await user_service.create_user(
            UserCreate(email="inactive@example.com", password="Pass123!")
        )

        # 一人を無効化
        await user_service.deactivate_user(inactive_user.user_id)

        # Act
        count = await user_service.get_users_count()

        # Assert
        assert count == 1

    @pytest.mark.asyncio
    async def test_password_validation_integration(self, user_service):
        """パスワード強度検証統合テスト"""
        from app.core.security import SecurityUtils

        # Arrange
        weak_passwords = [
            "short",  # 短すぎる
            "nouppercase123!",  # 大文字なし
            "NOLOWERCASE123!",  # 小文字なし
            "NoNumbers!",  # 数字なし
            "NoSpecialChars123",  # 特殊文字なし
        ]

        for weak_password in weak_passwords:
            # Act
            validation_result = SecurityUtils.validate_password_strength(weak_password)

            # Assert
            assert validation_result["is_valid"] is False
            assert len(validation_result["errors"]) > 0

        # 強いパスワードのテスト
        strong_password = "StrongPassword123!"
        validation_result = SecurityUtils.validate_password_strength(strong_password)
        assert validation_result["is_valid"] is True
        assert len(validation_result["errors"]) == 0