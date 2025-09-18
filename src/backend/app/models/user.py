"""
ユーザー関連モデル
ユーザー、ユーザープロファイル、ユーザーアクション、ユーザー求人マッピング
"""

from sqlalchemy import Column, String, Boolean, Integer, Decimal, DateTime, Date, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.models.base import Base

class Users(Base):
    """ユーザー"""
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="ユーザーID")
    email = Column(String(255), unique=True, nullable=False, comment="メールアドレス")
    password_hash = Column(String(255), nullable=False, comment="パスワードハッシュ")
    age_range = Column(String(20), comment="年齢層")
    gender = Column(String(10), comment="性別")
    is_active = Column(Boolean, default=True, comment="有効フラグ")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新日時")

    # リレーション
    profile = relationship("UserProfiles", back_populates="user", uselist=False)
    actions = relationship("UserActions", back_populates="user")
    job_mappings = relationship("UserJobMapping", back_populates="user")
    email_queues = relationship("DailyEmailQueue", back_populates="user")

class UserProfiles(Base):
    """ユーザープロファイル"""
    __tablename__ = "user_profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), primary_key=True, comment="ユーザーID")
    applied_pref_cds = Column(String(500), comment="応募都道府県コード集計")
    applied_city_cds = Column(String(1000), comment="応募市区町村コード集計")
    applied_occupation_cd1s = Column(String(500), comment="応募職種大分類コード集計")
    applied_occupation_cd2s = Column(String(500), comment="応募職種中分類コード集計")
    applied_occupation_cd3s = Column(String(500), comment="応募職種小分類コード集計")
    applied_jobtype_details = Column(String(500), comment="応募職種詳細コード集計")
    applied_employment_type_cds = Column(String(500), comment="応募雇用形態コード集計")
    applied_salary_type_cds = Column(String(500), comment="応募給与タイプコード集計")
    applied_salary_stats = Column(JSONB, comment="応募給与統計")
    applied_station_cds = Column(String(1000), comment="応募駅コード集計")
    applied_feature_codes = Column(String(1000), comment="応募特徴コード集計")
    applied_endcl_cds = Column(String(1000), comment="応募企業コード集計")
    total_applications = Column(Integer, default=0, comment="総応募数")
    avg_applied_score = Column(Decimal(10, 2), comment="応募求人平均スコア")
    avg_applied_fee = Column(Decimal(10, 2), comment="応募求人平均手数料")
    first_application_at = Column(DateTime(timezone=True), comment="初回応募日時")
    last_application_at = Column(DateTime(timezone=True), comment="最終応募日時")
    profile_updated_at = Column(DateTime(timezone=True), comment="プロファイル更新日時")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")

    # リレーション
    user = relationship("Users", back_populates="profile")

class UserActions(Base):
    """ユーザーアクション"""
    __tablename__ = "user_actions"

    action_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="アクションID")
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, comment="ユーザーID")
    job_id = Column(Integer, nullable=False, comment="求人ID")
    action_type = Column(String(20), nullable=False, comment="アクションタイプ")
    source_queue_id = Column(UUID(as_uuid=True), ForeignKey("daily_email_queue.queue_id"), comment="配信元キューID")
    source_type = Column(String(20), comment="アクション経路")
    source_metadata = Column(JSONB, comment="経路メタデータ")
    pref_cd = Column(Integer, comment="応募求人の都道府県コード")
    city_cd = Column(Integer, comment="応募求人の市区町村コード")
    occupation_cd1 = Column(Integer, comment="応募求人の職種大分類")
    occupation_cd2 = Column(Integer, comment="応募求人の職種中分類")
    occupation_cd3 = Column(Integer, comment="応募求人の職種小分類")
    jobtype_detail = Column(Integer, comment="応募求人の職種詳細")
    employment_type_cd = Column(Integer, comment="応募求人の雇用形態")
    salary_type_cd = Column(Integer, comment="応募求人の給与タイプ")
    min_salary = Column(Integer, comment="応募求人の最低給与")
    max_salary = Column(Integer, comment="応募求人の最高給与")
    station_cd = Column(Integer, comment="応募求人の駅コード")
    feature_codes = Column(String(500), comment="応募求人の特徴コード")
    endcl_cd = Column(String(50), comment="応募求人のエンドクライアント")
    fee = Column(Integer, comment="応募求人の手数料")
    action_date = Column(DateTime(timezone=True), server_default=func.now(), comment="アクション日時")
    context = Column(JSONB, comment="コンテキスト情報")

    # リレーション
    user = relationship("Users", back_populates="actions")
    email_queue = relationship("DailyEmailQueue", back_populates="user_actions")

class UserJobMapping(Base):
    """ユーザー求人マッピング"""
    __tablename__ = "user_job_mapping"

    mapping_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="マッピングID")
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, comment="ユーザーID")
    job_id = Column(Integer, nullable=False, comment="求人ID")
    mapping_date = Column(Date, nullable=False, comment="マッピング日")
    personalized_score = Column(Integer, comment="パーソナライズドスコア")
    rank_in_user = Column(Integer, comment="ユーザー内順位")
    is_selected = Column(Boolean, default=False, comment="配信選定フラグ")
    pick_id = Column(UUID(as_uuid=True), ForeignKey("daily_job_picks.pick_id"), comment="ピックID")
    selection_reason = Column(String(50), comment="選定理由")
    match_details = Column(JSONB, comment="マッチング詳細")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")

    # リレーション
    user = relationship("Users", back_populates="job_mappings")
    job_pick = relationship("DailyJobPicks", back_populates="user_mappings")