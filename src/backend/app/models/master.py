"""
マスターテーブルモデル
職種、都道府県、市区町村、雇用形態などの基本マスターデータ
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, Decimal, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base

class OccupationMaster(Base):
    """職種マスター"""
    __tablename__ = "occupation_master"

    occupation_cd1 = Column(Integer, primary_key=True, comment="職種大分類コード")
    occupation_cd2 = Column(Integer, primary_key=True, comment="職種中分類コード")
    occupation_cd3 = Column(Integer, primary_key=True, comment="職種小分類コード")
    occupation_name = Column(String(255), nullable=False, comment="職種名")
    jobtype_detail = Column(Integer, comment="職種詳細コード")
    jobtype_detail_name = Column(String(255), comment="職種詳細名")

class PrefectureMaster(Base):
    """都道府県マスター"""
    __tablename__ = "prefecture_master"

    pref_cd = Column(Integer, primary_key=True, comment="都道府県コード")
    url_segment = Column(String(50), comment="URL用セグメント")
    name = Column(String(50), nullable=False, comment="都道府県名")
    region = Column(String(20), comment="地域区分")
    category_id = Column(Integer, comment="カテゴリID")

    # リレーション
    cities = relationship("CityMaster", back_populates="prefecture")

class CityMaster(Base):
    """市区町村マスター"""
    __tablename__ = "city_master"

    city_cd = Column(Integer, primary_key=True, comment="市区町村コード")
    pref_cd = Column(Integer, ForeignKey("prefecture_master.pref_cd"), nullable=False, comment="都道府県コード")
    pref_name = Column(String(50), comment="都道府県名")
    name = Column(String(100), nullable=False, comment="市区町村名")
    name_with_gun = Column(String(100), comment="郡付き市区町村名")
    kana = Column(String(100), comment="よみがな")
    latitude = Column(Decimal(10, 8), comment="緯度")
    longitude = Column(Decimal(11, 8), comment="経度")
    is_conflicted_name = Column(Boolean, default=False, comment="重複名フラグ")
    is_special_city = Column(Boolean, default=False, comment="政令指定都市フラグ")
    is_special_city_top = Column(Boolean, default=False, comment="政令指定都市トップフラグ")
    special_city_top_city_cd = Column(Integer, comment="政令指定都市トップ市区町村コード")

    # リレーション
    prefecture = relationship("PrefectureMaster", back_populates="cities")
    adjacent_cities_from = relationship("AdjacentCities", foreign_keys="AdjacentCities.city_cd", back_populates="city")
    adjacent_cities_to = relationship("AdjacentCities", foreign_keys="AdjacentCities.adjacent_city_cd", back_populates="adjacent_city")

class AdjacentCities(Base):
    """隣接市区町村"""
    __tablename__ = "adjacent_cities"

    city_cd = Column(Integer, ForeignKey("city_master.city_cd"), primary_key=True, comment="市区町村コード")
    adjacent_city_cd = Column(Integer, ForeignKey("city_master.city_cd"), primary_key=True, comment="隣接市区町村コード")
    distance_km = Column(Decimal(5, 2), comment="距離（km）")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")

    # リレーション
    city = relationship("CityMaster", foreign_keys=[city_cd], back_populates="adjacent_cities_from")
    adjacent_city = relationship("CityMaster", foreign_keys=[adjacent_city_cd], back_populates="adjacent_cities_to")

class EmploymentTypeMaster(Base):
    """雇用形態マスター"""
    __tablename__ = "employment_type_master"

    employment_type_cd = Column(Integer, primary_key=True, comment="雇用形態コード")
    group_cd = Column(String(50), comment="グループコード")
    json_ld_type = Column(String(50), comment="JSON-LD用タイプ")
    name = Column(String(100), nullable=False, comment="雇用形態名")

class SalaryTypeMaster(Base):
    """給与タイプマスター"""
    __tablename__ = "salary_type_master"

    salary_type_cd = Column(Integer, primary_key=True, comment="給与タイプコード")
    json_ld_type = Column(String(50), comment="JSON-LD用タイプ")
    name = Column(String(100), nullable=False, comment="給与タイプ名")

class FeatureMaster(Base):
    """特徴マスター"""
    __tablename__ = "feature_master"

    feature_cd = Column(Integer, primary_key=True, comment="特徴コード")
    name = Column(String(255), nullable=False, comment="特徴名")
    group_name = Column(String(255), comment="グループ名")
    is_enabled = Column(Boolean, default=True, comment="有効フラグ")
    match_keywords = Column(Text, comment="マッチキーワード")
    ng_keywords = Column(Text, comment="NGキーワード")

class NeedsCategoryMaster(Base):
    """ニーズカテゴリマスター"""
    __tablename__ = "needs_category_master"

    category_id = Column(Integer, primary_key=True, autoincrement=True, comment="カテゴリID")
    category_name = Column(String(255), unique=True, nullable=False, comment="カテゴリ名")
    matching_type = Column(String(50), comment="マッチング方法")
    matching_value = Column(Text, comment="マッチング値")
    priority = Column(Integer, comment="優先順位")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")