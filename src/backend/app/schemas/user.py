"""
ユーザー関連スキーマ
リクエスト・レスポンスの型定義
"""

from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import datetime
import uuid

class UserBase(BaseModel):
    email: EmailStr
    age_range: Optional[str] = None
    gender: Optional[str] = None

class UserCreate(UserBase):
    password: str

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('パスワードは8文字以上である必要があります')
        return v

    @validator('age_range')
    def validate_age_range(cls, v):
        if v and v not in ['18-22', '23-27', '28-32', '33-37', '38-42', '43-47', '48-52', '53-57', '58-62', '63-67', '68+']:
            raise ValueError('無効な年齢層です')
        return v

    @validator('gender')
    def validate_gender(cls, v):
        if v and v not in ['男性', '女性', 'その他']:
            raise ValueError('無効な性別です')
        return v

class UserUpdate(BaseModel):
    age_range: Optional[str] = None
    gender: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(BaseModel):
    user_id: uuid.UUID
    email: str
    age_range: Optional[str]
    gender: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserProfileResponse(BaseModel):
    user_id: uuid.UUID
    applied_pref_cds: Optional[str]
    applied_city_cds: Optional[str]
    applied_occupation_cd1s: Optional[str]
    applied_occupation_cd2s: Optional[str]
    applied_occupation_cd3s: Optional[str]
    applied_jobtype_details: Optional[str]
    applied_employment_type_cds: Optional[str]
    applied_salary_type_cds: Optional[str]
    applied_salary_stats: Optional[dict]
    applied_station_cds: Optional[str]
    applied_feature_codes: Optional[str]
    applied_endcl_cds: Optional[str]
    total_applications: int
    avg_applied_score: Optional[float]
    avg_applied_fee: Optional[float]
    first_application_at: Optional[datetime]
    last_application_at: Optional[datetime]
    profile_updated_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class UserActionCreate(BaseModel):
    job_id: int
    action_type: str
    source_type: Optional[str] = "direct"
    source_metadata: Optional[dict] = None
    context: Optional[dict] = None

    @validator('action_type')
    def validate_action_type(cls, v):
        if v not in ['open', 'click', 'applied']:
            raise ValueError('無効なアクションタイプです')
        return v

    @validator('source_type')
    def validate_source_type(cls, v):
        if v and v not in ['email', 'direct', 'search']:
            raise ValueError('無効なソースタイプです')
        return v

class UserActionResponse(BaseModel):
    action_id: uuid.UUID
    user_id: uuid.UUID
    job_id: int
    action_type: str
    source_type: Optional[str]
    source_metadata: Optional[dict]
    action_date: datetime
    context: Optional[dict]

    class Config:
        from_attributes = True


# 認証関連スキーマ
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    access_token: str
    token_type: str