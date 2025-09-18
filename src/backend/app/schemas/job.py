"""
求人関連 Pydantic スキーマ
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime, date
from enum import Enum


class EmploymentTypeEnum(str, Enum):
    FULL_TIME = "1"
    PART_TIME = "3"
    CONTRACT = "6"
    TEMPORARY = "8"


class JobBase(BaseModel):
    application_name: str = Field(..., min_length=1, max_length=200, description="求人名")
    company_name: str = Field(..., min_length=1, max_length=100, description="企業名")
    employment_type_cd: int = Field(..., ge=1, le=8, description="雇用形態コード")
    min_salary: Optional[int] = Field(None, ge=0, description="最低給与")
    max_salary: Optional[int] = Field(None, ge=0, description="最高給与")
    salary: Optional[str] = Field(None, max_length=200, description="給与詳細")
    pref_cd: Optional[int] = Field(None, ge=1, le=47, description="都道府県コード")
    city_cd: Optional[int] = Field(None, description="市区町村コード")
    area: Optional[str] = Field(None, max_length=100, description="勤務地")
    fee: Optional[int] = Field(None, ge=0, description="手数料")
    job_contents: Optional[str] = Field(None, description="求人内容")
    job_contents_detail: Optional[str] = Field(None, description="求人内容詳細")
    welfare: Optional[str] = Field(None, max_length=500, description="福利厚生")
    requirement: Optional[str] = Field(None, max_length=500, description="応募要件")
    end_at: Optional[datetime] = Field(None, description="募集終了日時")

    @validator('max_salary')
    def validate_salary_range(cls, v, values):
        if v is not None and 'min_salary' in values and values['min_salary'] is not None:
            if v < values['min_salary']:
                raise ValueError('最高給与は最低給与以上である必要があります')
        return v


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    application_name: Optional[str] = Field(None, min_length=1, max_length=200)
    company_name: Optional[str] = Field(None, min_length=1, max_length=100)
    employment_type_cd: Optional[int] = Field(None, ge=1, le=8)
    min_salary: Optional[int] = Field(None, ge=0)
    max_salary: Optional[int] = Field(None, ge=0)
    salary: Optional[str] = Field(None, max_length=200)
    pref_cd: Optional[int] = Field(None, ge=1, le=47)
    city_cd: Optional[int] = Field(None)
    area: Optional[str] = Field(None, max_length=100)
    fee: Optional[int] = Field(None, ge=0)
    job_contents: Optional[str] = Field(None)
    job_contents_detail: Optional[str] = Field(None)
    welfare: Optional[str] = Field(None, max_length=500)
    requirement: Optional[str] = Field(None, max_length=500)
    end_at: Optional[datetime] = Field(None)
    disp_flg: Optional[bool] = Field(None, description="表示フラグ")


class JobResponse(JobBase):
    job_id: int
    reg_date: datetime
    mod_date: datetime
    del_flg: bool
    disp_flg: bool

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int = Field(..., description="総件数")
    skip: int = Field(..., description="スキップ件数")
    limit: int = Field(..., description="取得件数上限")
    has_more: bool = Field(..., description="続きがあるか")


class JobScoreResponse(BaseModel):
    job_id: int
    basic_score: float = Field(..., ge=0, le=100, description="基礎スコア")
    seo_score: float = Field(..., ge=0, le=100, description="SEOスコア")
    calculated_at: datetime


class JobScoreUpdate(BaseModel):
    basic_score: Optional[float] = Field(None, ge=0, le=100)
    seo_score: Optional[float] = Field(None, ge=0, le=100)


class JobSearchParams(BaseModel):
    keyword: Optional[str] = Field(None, max_length=100, description="検索キーワード")
    pref_codes: Optional[List[int]] = Field(None, description="都道府県コードリスト")
    employment_types: Optional[List[int]] = Field(None, description="雇用形態リスト")
    min_salary: Optional[int] = Field(None, ge=0, description="最低給与")
    max_salary: Optional[int] = Field(None, ge=0, description="最高給与")
    min_fee: Optional[int] = Field(None, ge=0, description="最低手数料")
    max_fee: Optional[int] = Field(None, ge=0, description="最高手数料")
    start_date: Optional[date] = Field(None, description="登録開始日")
    end_date: Optional[date] = Field(None, description="登録終了日")
    sort_by: str = Field("reg_date", regex="^(reg_date|fee|salary|job_id)$")
    sort_order: str = Field("desc", regex="^(asc|desc)$")
    skip: int = Field(0, ge=0)
    limit: int = Field(20, ge=1, le=100)