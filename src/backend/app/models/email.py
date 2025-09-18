"""
メール配信関連モデル
日次求人ピック、日次メール配信キュー
"""

from sqlalchemy import Column, String, Text, Integer, Date, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.models.base import Base

class DailyJobPicks(Base):
    """日次求人ピック"""
    __tablename__ = "daily_job_picks"

    pick_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="ピックID")
    job_id = Column(Integer, nullable=False, unique=True, comment="求人ID")
    pick_date = Column(Date, nullable=False, unique=True, comment="ピック日")
    client_cd = Column(String(50), comment="クライアントコード")
    endcl_cd = Column(String(50), comment="エンドクライアントコード")
    application_name = Column(Text, comment="求人タイトル")
    company_name = Column(String(255), comment="企業名")
    salary = Column(Text, comment="給与表示テキスト")
    hours = Column(Text, comment="勤務時間")
    pref_cd = Column(Integer, comment="都道府県コード")
    city_cd = Column(Integer, comment="市区町村コード")
    station_cd = Column(Integer, comment="駅コード")
    end_at = Column(DateTime(timezone=True), comment="掲載終了日時")
    needs_category = Column(String(255), comment="ニーズカテゴリ")
    occupation_category = Column(String(10), comment="職種カテゴリ")
    jobtype_detail = Column(Integer, comment="職種詳細コード")
    keyword_id = Column(Integer, ForeignKey("semrush_keywords.keyword_id"), comment="マッチしたキーワードID")
    job_score = Column(Integer, comment="求人スコア")
    email_title = Column(Text, comment="メールタイトル（LLM生成）")
    email_main_points = Column(Text, comment="メイン訴求点（LLM生成）")
    email_special_benefit = Column(Text, comment="特別特典（LLM生成）")
    email_url = Column(Text, comment="応募URL")
    email_metadata = Column(JSONB, comment="メール生成メタデータ")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")

    # リレーション
    keyword = relationship("SemrushKeywords", back_populates="daily_job_picks")
    user_mappings = relationship("UserJobMapping", back_populates="job_pick")

class DailyEmailQueue(Base):
    """日次メール配信キュー"""
    __tablename__ = "daily_email_queue"

    queue_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, comment="配信キューID")
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, unique=True, comment="ユーザーID")
    delivery_date = Column(Date, nullable=False, unique=True, comment="配信予定日")
    user_name = Column(String(100), comment="ユーザー名（メール表示用）")
    user_location = Column(String(200), comment="居住地")
    email_subject = Column(Text, comment="メール件名")
    email_catchphrase = Column(Text, comment="キャッチフレーズ")
    email_intro = Column(Text, comment="導入文")
    top5_jobs = Column(JSONB, comment="おすすめ求人TOP5")
    area_top10_jobs = Column(JSONB, comment="地域別TOP10")
    local_top10_jobs = Column(JSONB, comment="市区町村別TOP10")
    special_jobs = Column(JSONB, comment="お得バイトTOP10")
    total_job_count = Column(Integer, comment="総求人数")
    mypage_url = Column(Text, comment="マイページURL")
    unsubscribe_url = Column(Text, comment="配信停止URL")
    delivery_status = Column(String(20), default="pending", comment="配信ステータス")
    scheduled_at = Column(DateTime(timezone=True), comment="配信予定時刻")
    sent_at = Column(DateTime(timezone=True), comment="実配信時刻")
    delivery_metadata = Column(JSONB, comment="配信メタデータ")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")

    # リレーション
    user = relationship("Users", back_populates="email_queues")
    user_actions = relationship("UserActions", back_populates="email_queue")