"""
キーワード関連モデル
Semrushキーワード、キーワードスコアリング、求人エンリッチメント
"""

from sqlalchemy import Column, Integer, String, Text, Decimal, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base

class SemrushKeywords(Base):
    """Semrushキーワード"""
    __tablename__ = "semrush_keywords"

    keyword_id = Column(Integer, primary_key=True, autoincrement=True, comment="キーワードID")
    keyword = Column(Text, unique=True, nullable=False, comment="Semrushキーワード")
    intent = Column(Text, comment="検索意図")
    volume = Column(Integer, comment="月間検索ボリューム")
    keyword_difficulty = Column(Decimal(5, 2), comment="キーワード難易度")
    cpc_usd = Column(Decimal(10, 2), comment="クリック単価USD")
    serp_features = Column(Text, comment="SERP機能")
    potential_traffic = Column(Integer, comment="潜在トラフィック")
    personal_keyword_difficulty = Column(Integer, comment="個人キーワード難易度")
    positions = Column(Text, comment="検索順位情報")
    imported_at = Column(DateTime(timezone=True), server_default=func.now(), comment="インポート日時")

    # リレーション
    keyword_scorings = relationship("KeywordScoring", back_populates="keyword")
    daily_job_picks = relationship("DailyJobPicks", back_populates="keyword")

class KeywordScoring(Base):
    """キーワードスコアリング"""
    __tablename__ = "keyword_scoring"

    scoring_id = Column(Integer, primary_key=True, autoincrement=True, comment="スコアリングID")
    keyword_id = Column(Integer, ForeignKey("semrush_keywords.keyword_id"), nullable=False, comment="キーワードID")
    processed_keyword = Column(Text, comment="LLM加工後キーワード")
    expanded_keywords = Column(ARRAY(Text), comment="展開キーワード配列")
    base_score = Column(Integer, comment="基礎スコア")
    weight_factor = Column(Decimal(5, 2), comment="重み係数")
    scoring_rules = Column(JSONB, comment="スコアリングルール")
    llm_analysis = Column(Text, comment="LLM分析結果")
    processed_at = Column(DateTime(timezone=True), server_default=func.now(), comment="処理日時")

    # リレーション
    keyword = relationship("SemrushKeywords", back_populates="keyword_scorings")

class JobEnrichment(Base):
    """求人エンリッチメント"""
    __tablename__ = "job_enrichment"

    job_id = Column(Integer, ForeignKey("jobs.job_id"), primary_key=True, comment="求人ID")
    score = Column(Integer, comment="総合スコア")
    keyword_matches = Column(JSONB, comment="キーワードマッチ情報")
    needs_categories = Column(ARRAY(Text), comment="ニーズカテゴリー配列")
    occupation_category = Column(String(10), comment="職種カテゴリー")
    jobtype_detail = Column(Integer, comment="職種詳細コード")
    score_details = Column(JSONB, comment="スコア詳細")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新日時")

    # リレーション
    job = relationship("Jobs", back_populates="enrichment")