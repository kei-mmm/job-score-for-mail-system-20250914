"""
ユーザーサービス
ユーザー関連のビジネスロジック
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from typing import Optional, List
from uuid import UUID
import uuid
from datetime import datetime

from app.models.user import Users, UserProfiles, UserActions, UserJobMapping
from app.schemas.user import UserCreate, UserUpdate, UserActionCreate
from app.core.security import security_manager

class UserService:
    def __init__(self, db: Session):
        self.db = db

    async def get_user_by_id(self, user_id: UUID) -> Optional[Users]:
        """ユーザーIDでユーザーを取得"""
        return self.db.query(Users).filter(Users.user_id == user_id).first()

    async def get_user_by_email(self, email: str) -> Optional[Users]:
        """メールアドレスでユーザーを取得"""
        return self.db.query(Users).filter(Users.email == email).first()

    async def create_user(self, user_data: UserCreate) -> Users:
        """新規ユーザー作成"""
        # パスワードハッシュ化
        hashed_password = security_manager.hash_password(user_data.password)

        # ユーザー作成
        user = Users(
            user_id=uuid.uuid4(),
            email=user_data.email,
            password_hash=hashed_password,
            age_range=user_data.age_range,
            gender=user_data.gender,
            is_active=True
        )

        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        # ユーザープロファイル初期化
        profile = UserProfiles(
            user_id=user.user_id,
            total_applications=0
        )
        self.db.add(profile)
        self.db.commit()

        return user

    async def authenticate_user(self, email: str, password: str) -> Optional[Users]:
        """ユーザー認証"""
        user = await self.get_user_by_email(email)
        if not user:
            return None

        # パスワード検証（セキュリティホール修正）
        if not user.password_hash:
            # パスワードハッシュが設定されていない場合は認証失敗
            return None

        if not security_manager.verify_password(password, user.password_hash):
            return None

        # 認証成功時のみユーザーを返す
        return user

    async def update_user(self, user_id: UUID, user_data: UserUpdate) -> Optional[Users]:
        """ユーザー情報更新"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None

        for field, value in user_data.dict(exclude_unset=True).items():
            setattr(user, field, value)

        user.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(user)

        return user

    async def update_password(self, user_id: UUID, new_password: str) -> bool:
        """パスワード更新"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        hashed_password = security_manager.hash_password(new_password)
        user.password_hash = hashed_password
        user.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    async def deactivate_user(self, user_id: UUID) -> bool:
        """ユーザー無効化"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        user.is_active = False
        user.updated_at = datetime.utcnow()

        self.db.commit()
        return True

    async def get_user_profile(self, user_id: UUID) -> Optional[UserProfiles]:
        """ユーザープロファイル取得"""
        return self.db.query(UserProfiles).filter(UserProfiles.user_id == user_id).first()

    async def record_user_action(self, user_id: UUID, action_data: UserActionCreate) -> UserActions:
        """ユーザーアクション記録"""
        action = UserActions(
            action_id=uuid.uuid4(),
            user_id=user_id,
            job_id=action_data.job_id,
            action_type=action_data.action_type,
            source_type=action_data.source_type,
            source_metadata=action_data.source_metadata,
            context=action_data.context
        )

        self.db.add(action)
        self.db.commit()
        self.db.refresh(action)

        # プロファイル更新（応募の場合）
        if action_data.action_type == "applied":
            await self._update_user_profile_after_application(user_id, action_data.job_id)

        return action

    async def get_user_actions(
        self,
        user_id: UUID,
        action_type: Optional[str] = None,
        limit: int = 100
    ) -> List[UserActions]:
        """ユーザーアクション履歴取得"""
        query = self.db.query(UserActions).filter(UserActions.user_id == user_id)

        if action_type:
            query = query.filter(UserActions.action_type == action_type)

        return query.order_by(desc(UserActions.action_date)).limit(limit).all()

    async def get_user_job_mappings(
        self,
        user_id: UUID,
        mapping_date: Optional[str] = None,
        limit: int = 50
    ) -> List[UserJobMapping]:
        """ユーザー求人マッピング取得"""
        query = self.db.query(UserJobMapping).filter(UserJobMapping.user_id == user_id)

        if mapping_date:
            query = query.filter(UserJobMapping.mapping_date == mapping_date)

        return query.order_by(desc(UserJobMapping.personalized_score)).limit(limit).all()

    async def _update_user_profile_after_application(self, user_id: UUID, job_id: int):
        """応募後のプロファイル更新"""
        profile = await self.get_user_profile(user_id)
        if not profile:
            return

        # 総応募数更新
        profile.total_applications = (profile.total_applications or 0) + 1

        # 最終応募日時更新
        profile.last_application_at = datetime.utcnow()

        # 初回応募日時設定
        if not profile.first_application_at:
            profile.first_application_at = datetime.utcnow()

        # プロファイル更新日時
        profile.profile_updated_at = datetime.utcnow()

        self.db.commit()

    async def get_recommended_jobs(self, user_id: UUID, limit: int = 10) -> List[dict]:
        """おすすめ求人取得"""
        # 実際の実装では複雑なマッチングアルゴリズムを使用
        # ここでは仮の実装
        mappings = await self.get_user_job_mappings(user_id, limit=limit)

        recommended_jobs = []
        for mapping in mappings:
            recommended_jobs.append({
                "job_id": mapping.job_id,
                "personalized_score": mapping.personalized_score,
                "rank": mapping.rank_in_user,
                "match_details": mapping.match_details
            })

        return recommended_jobs

    async def get_users_count(self) -> int:
        """ユーザー総数取得"""
        return self.db.query(Users).filter(Users.is_active == True).count()

    async def get_active_users_today(self) -> int:
        """今日のアクティブユーザー数"""
        today = datetime.utcnow().date()
        return self.db.query(UserActions).filter(
            UserActions.action_date >= today
        ).distinct(UserActions.user_id).count()