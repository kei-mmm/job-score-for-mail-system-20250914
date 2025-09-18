# Web API実装仕様: バイト求人マッチングシステム

**作成日**: 2025-09-17
**スキーマバージョン**: 2.0.0
**対応フレームワーク**: FastAPI 0.104+ + Pydantic v2
**フロントエンド**: Next.js 14 App Router
**データベース**: Supabase (PostgreSQL 15)
**認証**: JWT + OAuth 2.0

## 1. 概要

バイト求人マッチングシステムのWeb API実装仕様書です。管理画面とモニタリング機能、フロントエンドNext.js 14との連携、FastAPI + Pydanticでの実装方式、APIセキュリティとパフォーマンス要件を詳細に定義します。

### 1.1 アーキテクチャ概要

```mermaid
graph TB
    A[Next.js 14 Frontend] -->|HTTPS/API| B[FastAPI Backend]
    B -->|SQLAlchemy| C[Supabase PostgreSQL]
    B -->|Redis| D[Cache Layer]
    B -->|Background Jobs| E[Celery Workers]

    B --> F[Authentication Service]
    B --> G[Job Matching Service]
    B --> H[User Profile Service]
    B --> I[Admin Dashboard Service]
    B --> J[Monitoring Service]

    K[External APIs] -->|Import| B
    B -->|Email/SMS| L[Notification Services]
```

### 1.2 データモデル準拠

本仕様は以下のデータモデルに完全準拠します：
- `data-model.md` v2.0.0: 全テーブル構造
- `scoring-algorithm-spec.md`: スコア計算ロジック
- `batch-system-spec.md`: バッチ処理連携

## 2. API設計原則

### 2.1 RESTful設計

```python
# APIエンドポイント設計原則
# GET    /api/v1/jobs           # 求人一覧取得
# POST   /api/v1/jobs           # 求人作成（管理者のみ）
# GET    /api/v1/jobs/{id}      # 求人詳細取得
# PUT    /api/v1/jobs/{id}      # 求人更新（管理者のみ）
# DELETE /api/v1/jobs/{id}      # 求人削除（管理者のみ）

# ネストしたリソースの場合
# GET    /api/v1/users/{user_id}/recommendations  # ユーザー推薦求人
# POST   /api/v1/users/{user_id}/applications     # 求人応募
# GET    /api/v1/users/{user_id}/applications     # 応募履歴
```

### 2.2 レスポンス形式の標準化

```python
# src/backend/app/schemas/common.py
from pydantic import BaseModel, Field
from typing import Generic, TypeVar, List, Optional, Dict, Any
from datetime import datetime

T = TypeVar('T')

class APIResponse(BaseModel, Generic[T]):
    """標準APIレスポンス形式"""
    success: bool = Field(..., description="処理成功フラグ")
    data: Optional[T] = Field(None, description="レスポンスデータ")
    message: Optional[str] = Field(None, description="メッセージ")
    errors: Optional[List[str]] = Field(None, description="エラー詳細")
    meta: Optional[Dict[str, Any]] = Field(None, description="メタデータ")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class PaginatedResponse(BaseModel, Generic[T]):
    """ページネーション対応レスポンス"""
    items: List[T] = Field(..., description="アイテム一覧")
    total: int = Field(..., description="総件数")
    page: int = Field(..., description="現在ページ")
    per_page: int = Field(..., description="1ページあたりの件数")
    total_pages: int = Field(..., description="総ページ数")
    has_next: bool = Field(..., description="次ページ有無")
    has_prev: bool = Field(..., description="前ページ有無")

class ErrorDetail(BaseModel):
    """エラー詳細"""
    field: Optional[str] = Field(None, description="エラーフィールド")
    code: str = Field(..., description="エラーコード")
    message: str = Field(..., description="エラーメッセージ")
    details: Optional[Dict[str, Any]] = Field(None, description="詳細情報")
```

### 2.3 バリデーション標準

```python
# src/backend/app/schemas/validation.py
from pydantic import BaseModel, validator, Field
from typing import Optional
import re

class JobSearchParams(BaseModel):
    """求人検索パラメータ"""
    keyword: Optional[str] = Field(None, max_length=100, description="キーワード")
    pref_cd: Optional[int] = Field(None, ge=1, le=47, description="都道府県コード")
    city_cd: Optional[int] = Field(None, ge=1, description="市区町村コード")
    occupation_cd1: Optional[int] = Field(None, ge=1, description="職種大分類")
    min_salary: Optional[int] = Field(None, ge=0, description="最低時給")
    max_salary: Optional[int] = Field(None, le=10000, description="最高時給")
    employment_type_cd: Optional[int] = Field(None, description="雇用形態コード")
    page: int = Field(1, ge=1, description="ページ番号")
    per_page: int = Field(20, ge=1, le=100, description="1ページあたりの件数")
    sort_by: Optional[str] = Field("score", description="ソート基準")
    order: Optional[str] = Field("desc", regex="^(asc|desc)$", description="ソート順")

    @validator('keyword')
    def validate_keyword(cls, v):
        if v and len(v.strip()) < 2:
            raise ValueError('キーワードは2文字以上で入力してください')
        return v.strip() if v else None

    @validator('max_salary')
    def validate_salary_range(cls, v, values):
        if v and 'min_salary' in values and values['min_salary']:
            if v < values['min_salary']:
                raise ValueError('最高時給は最低時給以上である必要があります')
        return v

class UserApplicationRequest(BaseModel):
    """求人応募リクエスト"""
    job_id: int = Field(..., description="求人ID")
    message: Optional[str] = Field(None, max_length=1000, description="応募メッセージ")
    contact_email: str = Field(..., description="連絡先メール")
    contact_phone: Optional[str] = Field(None, description="連絡先電話番号")

    @validator('contact_email')
    def validate_email(cls, v):
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, v):
            raise ValueError('有効なメールアドレスを入力してください')
        return v

    @validator('contact_phone')
    def validate_phone(cls, v):
        if v:
            phone_pattern = r'^[0-9-+().\s]{10,15}$'
            if not re.match(phone_pattern, v):
                raise ValueError('有効な電話番号を入力してください')
        return v
```

## 3. 管理者API設計

### 3.1 管理者認証・認可

```python
# src/backend/app/api/v1/endpoints/admin.py
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import List

from ...core.security import verify_admin_token, get_current_admin
from ...core.database import get_db
from ...schemas.admin import AdminUser, AdminDashboardStats, BatchStatus
from ...services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["admin"])
security = HTTPBearer()

@router.get("/dashboard/stats", response_model=APIResponse[AdminDashboardStats])
async def get_dashboard_stats(
    current_admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """管理画面ダッシュボード統計取得"""
    try:
        admin_service = AdminService(db)
        stats = await admin_service.get_dashboard_stats()

        return APIResponse(
            success=True,
            data=stats,
            message="ダッシュボード統計を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"統計データの取得に失敗しました: {str(e)}"
        )

@router.get("/batch/status", response_model=APIResponse[BatchStatus])
async def get_batch_status(
    current_admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """バッチ処理状況取得"""
    try:
        admin_service = AdminService(db)
        batch_status = await admin_service.get_batch_processing_status()

        return APIResponse(
            success=True,
            data=batch_status,
            message="バッチ処理状況を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"バッチ状況の取得に失敗しました: {str(e)}"
        )

@router.post("/batch/manual-trigger")
async def trigger_manual_batch(
    batch_type: str,
    current_admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """手動バッチ実行"""
    try:
        admin_service = AdminService(db)
        result = await admin_service.trigger_manual_batch(batch_type)

        return APIResponse(
            success=True,
            data=result,
            message=f"バッチ処理 {batch_type} を開始しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"バッチ処理の開始に失敗しました: {str(e)}"
        )
```

### 3.2 システム監視API

```python
# src/backend/app/api/v1/endpoints/monitoring.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from ...core.security import get_current_admin
from ...core.database import get_db
from ...schemas.monitoring import (
    SystemMetrics, PerformanceMetrics, UserStatistics,
    JobStatistics, AlertStatus, LogEntry
)
from ...services.monitoring_service import MonitoringService

router = APIRouter(prefix="/monitoring", tags=["monitoring"])

@router.get("/system/metrics", response_model=APIResponse[SystemMetrics])
async def get_system_metrics(
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """システムメトリクス取得"""
    try:
        monitoring_service = MonitoringService(db)
        metrics = await monitoring_service.get_real_time_metrics()

        return APIResponse(
            success=True,
            data=metrics,
            message="システムメトリクスを取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"メトリクスの取得に失敗しました: {str(e)}"
        )

@router.get("/performance/trends", response_model=APIResponse[List[PerformanceMetrics]])
async def get_performance_trends(
    days: int = Query(7, ge=1, le=90, description="過去何日分のデータを取得するか"),
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """パフォーマンス推移取得"""
    try:
        monitoring_service = MonitoringService(db)
        trends = await monitoring_service.get_performance_trends(days)

        return APIResponse(
            success=True,
            data=trends,
            message=f"過去{days}日のパフォーマンス推移を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"パフォーマンス推移の取得に失敗しました: {str(e)}"
        )

@router.get("/alerts/active", response_model=APIResponse[List[AlertStatus]])
async def get_active_alerts(
    severity: Optional[str] = Query(None, regex="^(info|warning|error|critical)$"),
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """アクティブアラート取得"""
    try:
        monitoring_service = MonitoringService(db)
        alerts = await monitoring_service.get_active_alerts(severity)

        return APIResponse(
            success=True,
            data=alerts,
            message="アクティブアラートを取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"アラートの取得に失敗しました: {str(e)}"
        )

@router.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """アラート確認"""
    try:
        monitoring_service = MonitoringService(db)
        result = await monitoring_service.acknowledge_alert(alert_id, current_admin.user_id)

        return APIResponse(
            success=True,
            data=result,
            message="アラートを確認しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"アラート確認に失敗しました: {str(e)}"
        )
```

### 3.3 ユーザー統計・管理API

```python
# src/backend/app/api/v1/endpoints/admin_users.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ...core.security import get_current_admin
from ...core.database import get_db
from ...schemas.admin import UserManagement, UserStatistics, UserActivity
from ...services.user_management_service import UserManagementService

router = APIRouter(prefix="/admin/users", tags=["admin-users"])

@router.get("/statistics", response_model=APIResponse[UserStatistics])
async def get_user_statistics(
    period: str = Query("30d", regex="^(7d|30d|90d|1y)$", description="統計期間"),
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """ユーザー統計取得"""
    try:
        user_service = UserManagementService(db)
        statistics = await user_service.get_user_statistics(period)

        return APIResponse(
            success=True,
            data=statistics,
            message=f"{period}のユーザー統計を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ユーザー統計の取得に失敗しました: {str(e)}"
        )

@router.get("/{user_id}/activity", response_model=APIResponse[List[UserActivity]])
async def get_user_activity(
    user_id: str,
    limit: int = Query(100, ge=1, le=1000, description="取得件数"),
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """ユーザー行動履歴取得"""
    try:
        user_service = UserManagementService(db)
        activities = await user_service.get_user_activity_log(user_id, limit)

        return APIResponse(
            success=True,
            data=activities,
            message="ユーザー行動履歴を取得しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"行動履歴の取得に失敗しました: {str(e)}"
        )

@router.put("/{user_id}/status")
async def update_user_status(
    user_id: str,
    is_active: bool,
    reason: Optional[str] = None,
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """ユーザーステータス変更"""
    try:
        user_service = UserManagementService(db)
        result = await user_service.update_user_status(
            user_id, is_active, reason, current_admin.user_id
        )

        action = "アクティブ化" if is_active else "非アクティブ化"
        return APIResponse(
            success=True,
            data=result,
            message=f"ユーザーを{action}しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"ユーザーステータス変更に失敗しました: {str(e)}"
        )
```

## 4. 求人API設計

### 4.1 求人検索・詳細取得API

```python
# src/backend/app/api/v1/endpoints/jobs.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ...core.database import get_db
from ...core.security import get_current_user_optional
from ...schemas.job import JobSummary, JobDetail, JobSearchParams
from ...schemas.common import PaginatedResponse, APIResponse
from ...services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["jobs"])

@router.get("/search", response_model=APIResponse[PaginatedResponse[JobSummary]])
async def search_jobs(
    search_params: JobSearchParams = Depends(),
    current_user = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """求人検索"""
    try:
        job_service = JobService(db)

        # パーソナライズ処理（ログインユーザーの場合）
        if current_user:
            results = await job_service.search_jobs_personalized(
                search_params, current_user.user_id
            )
        else:
            results = await job_service.search_jobs(search_params)

        return APIResponse(
            success=True,
            data=results,
            message="求人検索が完了しました",
            meta={
                "search_params": search_params.dict(),
                "personalized": current_user is not None
            }
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"求人検索に失敗しました: {str(e)}"
        )

@router.get("/{job_id}", response_model=APIResponse[JobDetail])
async def get_job_detail(
    job_id: int,
    current_user = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """求人詳細取得"""
    try:
        job_service = JobService(db)
        job_detail = await job_service.get_job_detail(job_id, current_user)

        if not job_detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="指定された求人が見つかりません"
            )

        return APIResponse(
            success=True,
            data=job_detail,
            message="求人詳細を取得しました"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"求人詳細の取得に失敗しました: {str(e)}"
        )

@router.get("/{job_id}/similar", response_model=APIResponse[List[JobSummary]])
async def get_similar_jobs(
    job_id: int,
    limit: int = Query(10, ge=1, le=50, description="取得件数"),
    current_user = Depends(get_current_user_optional),
    db: Session = Depends(get_db)
):
    """類似求人取得"""
    try:
        job_service = JobService(db)
        similar_jobs = await job_service.get_similar_jobs(job_id, limit, current_user)

        return APIResponse(
            success=True,
            data=similar_jobs,
            message="類似求人を取得しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"類似求人の取得に失敗しました: {str(e)}"
        )
```

### 4.2 求人スコア・統計API

```python
# src/backend/app/api/v1/endpoints/job_scoring.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any

from ...core.database import get_db
from ...core.security import get_current_user
from ...schemas.job import JobScoreDetail, ScoreBreakdown
from ...services.scoring_service import ScoringService

router = APIRouter(prefix="/jobs", tags=["job-scoring"])

@router.get("/{job_id}/score", response_model=APIResponse[JobScoreDetail])
async def get_job_score(
    job_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """求人スコア詳細取得"""
    try:
        scoring_service = ScoringService(db)
        score_detail = await scoring_service.get_job_score_detail(
            job_id, current_user.user_id
        )

        return APIResponse(
            success=True,
            data=score_detail,
            message="求人スコア詳細を取得しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"スコア詳細の取得に失敗しました: {str(e)}"
        )

@router.get("/{job_id}/score/breakdown", response_model=APIResponse[ScoreBreakdown])
async def get_score_breakdown(
    job_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """スコア内訳取得"""
    try:
        scoring_service = ScoringService(db)
        breakdown = await scoring_service.get_score_breakdown(
            job_id, current_user.user_id
        )

        return APIResponse(
            success=True,
            data=breakdown,
            message="スコア内訳を取得しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"スコア内訳の取得に失敗しました: {str(e)}"
        )
```

## 5. ユーザーAPI設計

### 5.1 プロファイル管理API

```python
# src/backend/app/api/v1/endpoints/users.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ...core.database import get_db
from ...core.security import get_current_user
from ...schemas.user import (
    UserProfile, UserProfileUpdate, UserPreferences,
    ApplicationHistory, RecommendedJobs
)
from ...services.user_profile_service import UserProfileService

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/me/profile", response_model=APIResponse[UserProfile])
async def get_my_profile(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザープロファイル取得"""
    try:
        profile_service = UserProfileService(db)
        profile = await profile_service.get_user_profile(current_user.user_id)

        return APIResponse(
            success=True,
            data=profile,
            message="プロファイルを取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"プロファイルの取得に失敗しました: {str(e)}"
        )

@router.put("/me/profile", response_model=APIResponse[UserProfile])
async def update_my_profile(
    profile_update: UserProfileUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザープロファイル更新"""
    try:
        profile_service = UserProfileService(db)
        updated_profile = await profile_service.update_user_profile(
            current_user.user_id, profile_update
        )

        return APIResponse(
            success=True,
            data=updated_profile,
            message="プロファイルを更新しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"プロファイル更新に失敗しました: {str(e)}"
        )

@router.get("/me/preferences", response_model=APIResponse[UserPreferences])
async def get_my_preferences(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザー設定取得"""
    try:
        profile_service = UserProfileService(db)
        preferences = await profile_service.get_user_preferences(current_user.user_id)

        return APIResponse(
            success=True,
            data=preferences,
            message="ユーザー設定を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"設定の取得に失敗しました: {str(e)}"
        )

@router.put("/me/preferences", response_model=APIResponse[UserPreferences])
async def update_my_preferences(
    preferences: UserPreferences,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ユーザー設定更新"""
    try:
        profile_service = UserProfileService(db)
        updated_preferences = await profile_service.update_user_preferences(
            current_user.user_id, preferences
        )

        return APIResponse(
            success=True,
            data=updated_preferences,
            message="ユーザー設定を更新しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"設定更新に失敗しました: {str(e)}"
        )
```

### 5.2 応募履歴・推薦API

```python
# src/backend/app/api/v1/endpoints/applications.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ...core.database import get_db
from ...core.security import get_current_user
from ...schemas.application import (
    ApplicationRequest, Application, ApplicationStatus
)
from ...schemas.common import PaginatedResponse, APIResponse
from ...services.application_service import ApplicationService

router = APIRouter(prefix="/users/me", tags=["applications"])

@router.post("/applications", response_model=APIResponse[Application])
async def apply_for_job(
    application_request: ApplicationRequest,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """求人応募"""
    try:
        application_service = ApplicationService(db)
        application = await application_service.create_application(
            current_user.user_id, application_request
        )

        return APIResponse(
            success=True,
            data=application,
            message="応募が完了しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"応募処理に失敗しました: {str(e)}"
        )

@router.get("/applications", response_model=APIResponse[PaginatedResponse[Application]])
async def get_my_applications(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, description="ステータスフィルター"),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """応募履歴取得"""
    try:
        application_service = ApplicationService(db)
        applications = await application_service.get_user_applications(
            current_user.user_id, page, per_page, status_filter
        )

        return APIResponse(
            success=True,
            data=applications,
            message="応募履歴を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"応募履歴の取得に失敗しました: {str(e)}"
        )

@router.get("/recommendations", response_model=APIResponse[List[RecommendedJobs]])
async def get_my_recommendations(
    limit: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """推薦求人取得"""
    try:
        from ...services.recommendation_service import RecommendationService

        recommendation_service = RecommendationService(db)
        recommendations = await recommendation_service.get_user_recommendations(
            current_user.user_id, limit
        )

        return APIResponse(
            success=True,
            data=recommendations,
            message="推薦求人を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"推薦求人の取得に失敗しました: {str(e)}"
        )

@router.get("/applications/{application_id}", response_model=APIResponse[Application])
async def get_application_detail(
    application_id: str,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """応募詳細取得"""
    try:
        application_service = ApplicationService(db)
        application = await application_service.get_application_detail(
            application_id, current_user.user_id
        )

        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="指定された応募が見つかりません"
            )

        return APIResponse(
            success=True,
            data=application,
            message="応募詳細を取得しました"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"応募詳細の取得に失敗しました: {str(e)}"
        )
```

## 6. データ管理API設計

### 6.1 マスターデータAPI

```python
# src/backend/app/api/v1/endpoints/master_data.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from fastapi_cache.decorator import cache

from ...core.database import get_db
from ...schemas.master import (
    Prefecture, City, Occupation, EmploymentType,
    SalaryType, Feature, Station
)
from ...services.master_data_service import MasterDataService

router = APIRouter(prefix="/master", tags=["master-data"])

@router.get("/prefectures", response_model=APIResponse[List[Prefecture]])
@cache(expire=3600)  # 1時間キャッシュ
async def get_prefectures(db: Session = Depends(get_db)):
    """都道府県一覧取得"""
    try:
        master_service = MasterDataService(db)
        prefectures = await master_service.get_all_prefectures()

        return APIResponse(
            success=True,
            data=prefectures,
            message="都道府県一覧を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"都道府県一覧の取得に失敗しました: {str(e)}"
        )

@router.get("/prefectures/{pref_cd}/cities", response_model=APIResponse[List[City]])
@cache(expire=3600)
async def get_cities_by_prefecture(
    pref_cd: int,
    db: Session = Depends(get_db)
):
    """都道府県別市区町村取得"""
    try:
        master_service = MasterDataService(db)
        cities = await master_service.get_cities_by_prefecture(pref_cd)

        return APIResponse(
            success=True,
            data=cities,
            message="市区町村一覧を取得しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"市区町村一覧の取得に失敗しました: {str(e)}"
        )

@router.get("/occupations", response_model=APIResponse[List[Occupation]])
@cache(expire=3600)
async def get_occupations(
    level: Optional[int] = None,
    parent_cd: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """職種一覧取得"""
    try:
        master_service = MasterDataService(db)
        occupations = await master_service.get_occupations(level, parent_cd)

        return APIResponse(
            success=True,
            data=occupations,
            message="職種一覧を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"職種一覧の取得に失敗しました: {str(e)}"
        )

@router.get("/employment-types", response_model=APIResponse[List[EmploymentType]])
@cache(expire=3600)
async def get_employment_types(db: Session = Depends(get_db)):
    """雇用形態一覧取得"""
    try:
        master_service = MasterDataService(db)
        employment_types = await master_service.get_all_employment_types()

        return APIResponse(
            success=True,
            data=employment_types,
            message="雇用形態一覧を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"雇用形態一覧の取得に失敗しました: {str(e)}"
        )
```

### 6.2 配信設定API

```python
# src/backend/app/api/v1/endpoints/email_settings.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ...core.database import get_db
from ...core.security import get_current_user, get_current_admin
from ...schemas.email import (
    EmailSettings, EmailTemplate, DeliverySchedule,
    UnsubscribeRequest
)
from ...services.email_settings_service import EmailSettingsService

router = APIRouter(prefix="/email", tags=["email-settings"])

@router.get("/settings", response_model=APIResponse[EmailSettings])
async def get_email_settings(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """メール配信設定取得"""
    try:
        email_service = EmailSettingsService(db)
        settings = await email_service.get_user_email_settings(current_user.user_id)

        return APIResponse(
            success=True,
            data=settings,
            message="メール配信設定を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"設定取得に失敗しました: {str(e)}"
        )

@router.put("/settings", response_model=APIResponse[EmailSettings])
async def update_email_settings(
    settings: EmailSettings,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """メール配信設定更新"""
    try:
        email_service = EmailSettingsService(db)
        updated_settings = await email_service.update_user_email_settings(
            current_user.user_id, settings
        )

        return APIResponse(
            success=True,
            data=updated_settings,
            message="メール配信設定を更新しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"設定更新に失敗しました: {str(e)}"
        )

@router.post("/unsubscribe", response_model=APIResponse[dict])
async def unsubscribe_from_emails(
    unsubscribe_request: UnsubscribeRequest,
    db: Session = Depends(get_db)
):
    """メール配信停止"""
    try:
        email_service = EmailSettingsService(db)
        result = await email_service.unsubscribe_user(unsubscribe_request)

        return APIResponse(
            success=True,
            data=result,
            message="メール配信を停止しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"配信停止に失敗しました: {str(e)}"
        )

# 管理者専用エンドポイント
@router.get("/admin/templates", response_model=APIResponse[List[EmailTemplate]])
async def get_email_templates(
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """メールテンプレート一覧取得（管理者用）"""
    try:
        email_service = EmailSettingsService(db)
        templates = await email_service.get_all_email_templates()

        return APIResponse(
            success=True,
            data=templates,
            message="メールテンプレート一覧を取得しました"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"テンプレート取得に失敗しました: {str(e)}"
        )

@router.put("/admin/templates/{template_id}", response_model=APIResponse[EmailTemplate])
async def update_email_template(
    template_id: str,
    template: EmailTemplate,
    current_admin = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """メールテンプレート更新（管理者用）"""
    try:
        email_service = EmailSettingsService(db)
        updated_template = await email_service.update_email_template(
            template_id, template, current_admin.user_id
        )

        return APIResponse(
            success=True,
            data=updated_template,
            message="メールテンプレートを更新しました"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"テンプレート更新に失敗しました: {str(e)}"
        )
```

## 7. セキュリティ実装

### 7.1 JWT認証・認可

```python
# src/backend/app/core/security.py
from datetime import datetime, timedelta
from typing import Any, Union, Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from ..models.user import User
from ..schemas.token import TokenPayload

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class SecurityManager:
    """セキュリティ管理クラス"""

    def __init__(self):
        self.algorithm = settings.JWT_ALGORITHM
        self.access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expire_days = settings.REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(
        self, subject: Union[str, Any], expires_delta: timedelta = None
    ) -> str:
        """アクセストークン生成"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.access_token_expire_minutes
            )

        to_encode = {
            "exp": expire,
            "sub": str(subject),
            "type": "access"
        }

        encoded_jwt = jwt.encode(
            to_encode, settings.SECRET_KEY, algorithm=self.algorithm
        )
        return encoded_jwt

    def create_refresh_token(self, subject: Union[str, Any]) -> str:
        """リフレッシュトークン生成"""
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)

        to_encode = {
            "exp": expire,
            "sub": str(subject),
            "type": "refresh"
        }

        encoded_jwt = jwt.encode(
            to_encode, settings.SECRET_KEY, algorithm=self.algorithm
        )
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[TokenPayload]:
        """トークン検証"""
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[self.algorithm]
            )
            token_data = TokenPayload(**payload)
            return token_data
        except JWTError:
            return None

    def hash_password(self, password: str) -> str:
        """パスワードハッシュ化"""
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """パスワード検証"""
        return pwd_context.verify(plain_password, hashed_password)

security_manager = SecurityManager()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """現在のユーザー取得"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="認証が必要です",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token_data = security_manager.verify_token(credentials.credentials)
        if token_data is None or token_data.type != "access":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.user_id == token_data.sub).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="非アクティブユーザーです"
        )

    return user

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """現在のユーザー取得（オプショナル）"""
    if credentials is None:
        return None

    try:
        token_data = security_manager.verify_token(credentials.credentials)
        if token_data is None or token_data.type != "access":
            return None

        user = db.query(User).filter(User.user_id == token_data.sub).first()
        if user and user.is_active:
            return user
    except:
        pass

    return None

async def get_current_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """管理者権限チェック"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="管理者権限が必要です"
        )
    return current_user
```

### 7.2 レート制限・セキュリティミドルウェア

```python
# src/backend/app/core/middleware.py
from fastapi import Request, HTTPException, status
from fastapi.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import time
import redis
from typing import Dict, Set
import logging

from .config import settings

# Redis接続（レート制限用）
redis_client = redis.Redis.from_url(settings.REDIS_URL) if settings.REDIS_URL else None

class RateLimitMiddleware(BaseHTTPMiddleware):
    """レート制限ミドルウェア"""

    def __init__(self, app, redis_client=None):
        super().__init__(app)
        self.redis_client = redis_client
        self.rate_limits = {
            # パス別レート制限設定
            "/api/v1/auth/login": {"requests": 5, "window": 300},  # 5回/5分
            "/api/v1/auth/register": {"requests": 3, "window": 300},  # 3回/5分
            "/api/v1/jobs/search": {"requests": 100, "window": 60},  # 100回/1分
            "/api/v1/admin": {"requests": 50, "window": 60},  # 50回/1分（管理API）
            "default": {"requests": 200, "window": 60}  # デフォルト: 200回/1分
        }

    async def dispatch(self, request: Request, call_next):
        client_ip = self.get_client_ip(request)
        path = request.url.path

        # レート制限チェック
        if not await self.check_rate_limit(client_ip, path):
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "message": "リクエスト数が制限を超過しました。しばらく待ってから再試行してください。",
                    "errors": ["RATE_LIMIT_EXCEEDED"]
                }
            )

        # リクエスト処理時間の測定
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time

        # レスポンスヘッダーに処理時間を追加
        response.headers["X-Process-Time"] = str(process_time)

        return response

    def get_client_ip(self, request: Request) -> str:
        """クライアントIPの取得"""
        # プロキシ経由の場合はX-Forwarded-Forヘッダーを確認
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        # X-Real-IPヘッダーを確認
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # 直接接続の場合
        return request.client.host

    async def check_rate_limit(self, client_ip: str, path: str) -> bool:
        """レート制限チェック"""
        if not self.redis_client:
            return True  # Redis未設定の場合は制限なし

        # パスに応じた制限設定を取得
        limit_config = self.rate_limits.get(path)
        if not limit_config:
            # 管理APIの場合
            if path.startswith("/api/v1/admin"):
                limit_config = self.rate_limits["/api/v1/admin"]
            else:
                limit_config = self.rate_limits["default"]

        key = f"rate_limit:{client_ip}:{path}"
        current_requests = self.redis_client.get(key)

        if current_requests is None:
            # 初回リクエスト
            self.redis_client.setex(key, limit_config["window"], 1)
            return True

        current_requests = int(current_requests)
        if current_requests >= limit_config["requests"]:
            return False

        # リクエスト数をインクリメント
        self.redis_client.incr(key)
        return True

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """セキュリティヘッダーミドルウェア"""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # セキュリティヘッダーの追加
        response.headers.update({
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self'; "
                "connect-src 'self'; "
                "frame-ancestors 'none'"
            )
        })

        return response

class SQLInjectionProtectionMiddleware(BaseHTTPMiddleware):
    """SQLインジェクション保護ミドルウェア"""

    SUSPICIOUS_PATTERNS = [
        r"(?i)(union\s+select)",
        r"(?i)(drop\s+table)",
        r"(?i)(delete\s+from)",
        r"(?i)(insert\s+into)",
        r"(?i)(update\s+\w+\s+set)",
        r"(?i)(script\s*>)",
        r"(?i)(<\s*script)",
        r"(?i)(javascript:)",
        r"(?i)(expression\s*\()",
        r"(?i)(exec\s*\()",
        r"(?i)(waitfor\s+delay)"
    ]

    async def dispatch(self, request: Request, call_next):
        # リクエストボディの検査（POST/PUTの場合）
        if request.method in ["POST", "PUT", "PATCH"]:
            body = await request.body()
            body_str = body.decode("utf-8", errors="ignore")

            if self.contains_suspicious_content(body_str):
                logging.warning(f"Suspicious request detected from {request.client.host}: {body_str[:200]}")
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "success": False,
                        "message": "不正なリクエストです",
                        "errors": ["INVALID_REQUEST_CONTENT"]
                    }
                )

            # リクエストボディを復元
            async def receive():
                return {"type": "http.request", "body": body}

            request._receive = receive

        # クエリパラメータの検査
        for key, value in request.query_params.items():
            if self.contains_suspicious_content(value):
                logging.warning(f"Suspicious query param detected from {request.client.host}: {key}={value}")
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "success": False,
                        "message": "不正なクエリパラメータです",
                        "errors": ["INVALID_QUERY_PARAMETER"]
                    }
                )

        return await call_next(request)

    def contains_suspicious_content(self, content: str) -> bool:
        """怪しいコンテンツの検出"""
        import re
        for pattern in self.SUSPICIOUS_PATTERNS:
            if re.search(pattern, content):
                return True
        return False

def setup_middleware(app):
    """ミドルウェアの設定"""

    # CORS設定
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_HOSTS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["*"],
    )

    # 信頼できるホスト制限
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS
    )

    # カスタムミドルウェア
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(SQLInjectionProtectionMiddleware)

    if settings.ENABLE_RATE_LIMITING:
        app.add_middleware(RateLimitMiddleware, redis_client=redis_client)
```

## 8. Next.js 14連携仕様

### 8.1 Next.js用TypeScript型定義

```typescript
// src/frontend/types/api.ts
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  message?: string;
  errors?: string[];
  meta?: Record<string, any>;
  timestamp: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

// 求人関連型定義
export interface JobSummary {
  job_id: number;
  application_name: string;
  company_name: string;
  salary: string;
  hours: string;
  pref_name: string;
  city_name: string;
  station_name?: string;
  employment_type: string;
  occupation_category: string;
  end_at: string;
  score: number;
  personalized_score?: number;
  fee: number;
  is_new: boolean;
  image_url?: string;
}

export interface JobDetail extends JobSummary {
  job_contents: string;
  job_contents_detail?: string;
  welfare?: string;
  requirement?: string;
  business?: string;
  traffic?: string;
  area_address?: string;
  contact_name?: string;
  contact_tel?: string;
  contact_email?: string;
  url?: string;
  images: JobImage[];
  free_fields: FreeField[];
  score_breakdown: ScoreBreakdown;
  similar_jobs: JobSummary[];
}

export interface JobSearchParams {
  keyword?: string;
  pref_cd?: number;
  city_cd?: number;
  occupation_cd1?: number;
  min_salary?: number;
  max_salary?: number;
  employment_type_cd?: number;
  page?: number;
  per_page?: number;
  sort_by?: string;
  order?: 'asc' | 'desc';
}

// ユーザー関連型定義
export interface UserProfile {
  user_id: string;
  email: string;
  age_range?: string;
  gender?: string;
  preferred_locations: number[];
  preferred_occupations: number[];
  preferred_employment_types: number[];
  salary_expectations: {
    min: number;
    max: number;
  };
  email_notifications_enabled: boolean;
  profile_completion_rate: number;
  created_at: string;
  updated_at: string;
}

export interface Application {
  application_id: string;
  job_id: number;
  job_title: string;
  company_name: string;
  applied_at: string;
  status: 'pending' | 'reviewing' | 'accepted' | 'rejected';
  message?: string;
  contact_email: string;
  contact_phone?: string;
  response_message?: string;
  response_at?: string;
}

// マスターデータ型定義
export interface Prefecture {
  pref_cd: number;
  name: string;
  region: string;
  url_segment: string;
}

export interface City {
  city_cd: number;
  pref_cd: number;
  name: string;
  pref_name: string;
  latitude: number;
  longitude: number;
}

export interface Occupation {
  occupation_cd1: number;
  occupation_cd2?: number;
  occupation_cd3?: number;
  occupation_name: string;
  jobtype_detail?: number;
  jobtype_detail_name?: string;
}

// 管理画面関連型定義
export interface AdminDashboardStats {
  total_users: number;
  active_users: number;
  total_jobs: number;
  active_jobs: number;
  daily_applications: number;
  monthly_applications: number;
  email_delivery_rate: number;
  system_status: 'healthy' | 'warning' | 'critical';
  last_batch_execution: string;
  last_batch_status: 'success' | 'failed' | 'running';
}

export interface SystemMetrics {
  cpu_usage: number;
  memory_usage: number;
  disk_usage: number;
  database_connections: number;
  active_sessions: number;
  request_rate: number;
  error_rate: number;
  response_time: number;
}
```

### 8.2 Next.js APIクライアント実装

```typescript
// src/frontend/lib/api-client.ts
import { ApiResponse, PaginatedResponse } from '@/types/api';

class ApiClient {
  private baseURL: string;
  private defaultHeaders: HeadersInit;

  constructor() {
    this.baseURL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api/v1';
    this.defaultHeaders = {
      'Content-Type': 'application/json',
    };
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const url = `${this.baseURL}${endpoint}`;

    // トークンの取得（サーバーサイド・クライアントサイド両対応）
    const token = this.getAuthToken();

    const config: RequestInit = {
      ...options,
      headers: {
        ...this.defaultHeaders,
        ...(token && { Authorization: `Bearer ${token}` }),
        ...options.headers,
      },
    };

    try {
      const response = await fetch(url, config);

      // レート制限エラーの処理
      if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After');
        throw new Error(`レート制限に達しました。${retryAfter}秒後に再試行してください。`);
      }

      const data: ApiResponse<T> = await response.json();

      if (!response.ok) {
        throw new Error(data.message || 'APIエラーが発生しました');
      }

      return data;
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('ネットワークエラーが発生しました');
    }
  }

  private getAuthToken(): string | null {
    // クライアントサイドでの実行かチェック
    if (typeof window !== 'undefined') {
      return localStorage.getItem('auth_token');
    }

    // サーバーサイドでの実行時はcookieから取得
    // 実装はNext.js App Routerのcontext使用を想定
    return null;
  }

  // 認証API
  async login(email: string, password: string): Promise<ApiResponse<{ access_token: string; refresh_token: string; user: any }>> {
    return this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
  }

  async refreshToken(refreshToken: string): Promise<ApiResponse<{ access_token: string }>> {
    return this.request('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  }

  // 求人API
  async searchJobs(params: JobSearchParams): Promise<ApiResponse<PaginatedResponse<JobSummary>>> {
    const queryString = new URLSearchParams(
      Object.entries(params).filter(([_, value]) => value != null) as [string, string][]
    ).toString();

    return this.request(`/jobs/search?${queryString}`);
  }

  async getJobDetail(jobId: number): Promise<ApiResponse<JobDetail>> {
    return this.request(`/jobs/${jobId}`);
  }

  async getSimilarJobs(jobId: number, limit: number = 10): Promise<ApiResponse<JobSummary[]>> {
    return this.request(`/jobs/${jobId}/similar?limit=${limit}`);
  }

  // ユーザーAPI
  async getUserProfile(): Promise<ApiResponse<UserProfile>> {
    return this.request('/users/me/profile');
  }

  async updateUserProfile(profile: Partial<UserProfile>): Promise<ApiResponse<UserProfile>> {
    return this.request('/users/me/profile', {
      method: 'PUT',
      body: JSON.stringify(profile),
    });
  }

  async getUserApplications(page: number = 1, perPage: number = 20): Promise<ApiResponse<PaginatedResponse<Application>>> {
    return this.request(`/users/me/applications?page=${page}&per_page=${perPage}`);
  }

  async applyForJob(applicationRequest: ApplicationRequest): Promise<ApiResponse<Application>> {
    return this.request('/users/me/applications', {
      method: 'POST',
      body: JSON.stringify(applicationRequest),
    });
  }

  async getRecommendations(limit: number = 20): Promise<ApiResponse<JobSummary[]>> {
    return this.request(`/users/me/recommendations?limit=${limit}`);
  }

  // マスターデータAPI
  async getPrefectures(): Promise<ApiResponse<Prefecture[]>> {
    return this.request('/master/prefectures');
  }

  async getCitiesByPrefecture(prefCd: number): Promise<ApiResponse<City[]>> {
    return this.request(`/master/prefectures/${prefCd}/cities`);
  }

  async getOccupations(level?: number, parentCd?: number): Promise<ApiResponse<Occupation[]>> {
    const params = new URLSearchParams();
    if (level) params.append('level', level.toString());
    if (parentCd) params.append('parent_cd', parentCd.toString());

    const queryString = params.toString();
    return this.request(`/master/occupations${queryString ? `?${queryString}` : ''}`);
  }

  // 管理者API
  async getAdminDashboardStats(): Promise<ApiResponse<AdminDashboardStats>> {
    return this.request('/admin/dashboard/stats');
  }

  async getSystemMetrics(): Promise<ApiResponse<SystemMetrics>> {
    return this.request('/monitoring/system/metrics');
  }

  async getBatchStatus(): Promise<ApiResponse<BatchStatus>> {
    return this.request('/admin/batch/status');
  }

  async triggerManualBatch(batchType: string): Promise<ApiResponse<any>> {
    return this.request('/admin/batch/manual-trigger', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: `batch_type=${encodeURIComponent(batchType)}`,
    });
  }
}

export const apiClient = new ApiClient();
```

### 8.3 Next.js App Router統合例

```typescript
// app/jobs/search/page.tsx
import { Suspense } from 'react';
import { JobSearchForm } from '@/components/job-search-form';
import { JobSearchResults } from '@/components/job-search-results';
import { JobSearchParams } from '@/types/api';

interface PageProps {
  searchParams: JobSearchParams;
}

export default async function JobSearchPage({ searchParams }: PageProps) {
  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">求人検索</h1>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        <aside className="lg:col-span-1">
          <JobSearchForm defaultValues={searchParams} />
        </aside>

        <main className="lg:col-span-3">
          <Suspense fallback={<div>検索中...</div>}>
            <JobSearchResults searchParams={searchParams} />
          </Suspense>
        </main>
      </div>
    </div>
  );
}

// app/jobs/[id]/page.tsx
import { notFound } from 'next/navigation';
import { apiClient } from '@/lib/api-client';
import { JobDetailView } from '@/components/job-detail-view';

interface PageProps {
  params: { id: string };
}

export default async function JobDetailPage({ params }: PageProps) {
  try {
    const response = await apiClient.getJobDetail(parseInt(params.id));

    if (!response.success || !response.data) {
      notFound();
    }

    return <JobDetailView job={response.data} />;
  } catch (error) {
    notFound();
  }
}

// app/admin/dashboard/page.tsx
import { DashboardStats } from '@/components/admin/dashboard-stats';
import { SystemMetrics } from '@/components/admin/system-metrics';
import { BatchStatus } from '@/components/admin/batch-status';
import { requireAdmin } from '@/lib/auth';

export default async function AdminDashboardPage() {
  await requireAdmin(); // 管理者権限チェック

  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold">管理ダッシュボード</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <DashboardStats />
        <SystemMetrics />
      </div>

      <BatchStatus />
    </div>
  );
}
```

## 9. パフォーマンス最適化

### 9.1 データベースクエリ最適化

```python
# src/backend/app/services/optimizations/query_optimizer.py
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload, joinedload
from typing import List, Dict, Any
import asyncio

class DatabaseQueryOptimizer:
    """データベースクエリ最適化クラス"""

    def __init__(self, db_session: Session):
        self.db = db_session

    async def optimize_job_search_query(
        self, search_params: Dict[str, Any], user_id: str = None
    ) -> Dict[str, Any]:
        """求人検索クエリの最適化"""

        # 基本クエリの構築
        query = (
            select(Job, JobEnrichment.score, JobEnrichment.keyword_matches)
            .join(JobEnrichment, Job.job_id == JobEnrichment.job_id, isouter=True)
            .where(Job.is_delivery == True)
            .where(Job.end_at > func.current_date())
            .where(Job.fee > 500)
        )

        # 検索条件の適用（インデックス活用）
        if search_params.get('pref_cd'):
            query = query.where(Job.pref_cd == search_params['pref_cd'])

        if search_params.get('city_cd'):
            query = query.where(Job.city_cd == search_params['city_cd'])

        if search_params.get('occupation_cd1'):
            query = query.where(Job.occupation_cd1 == search_params['occupation_cd1'])

        if search_params.get('employment_type_cd'):
            query = query.where(Job.employment_type_cd == search_params['employment_type_cd'])

        if search_params.get('min_salary'):
            query = query.where(Job.min_salary >= search_params['min_salary'])

        if search_params.get('max_salary'):
            query = query.where(Job.max_salary <= search_params['max_salary'])

        # キーワード検索（全文検索インデックス活用）
        if search_params.get('keyword'):
            keyword = search_params['keyword']
            query = query.where(
                func.to_tsvector('japanese',
                    func.coalesce(Job.application_name, '') + ' ' +
                    func.coalesce(Job.job_contents, '') + ' ' +
                    func.coalesce(Job.company_name, '')
                ).op('@@')(func.plainto_tsquery('japanese', keyword))
            )

        # ユーザー固有の最適化
        if user_id:
            query = await self._apply_user_specific_optimization(query, user_id)

        # ソート処理（インデックス活用）
        sort_by = search_params.get('sort_by', 'score')
        order = search_params.get('order', 'desc')

        if sort_by == 'score':
            if order == 'desc':
                query = query.order_by(JobEnrichment.score.desc().nullslast())
            else:
                query = query.order_by(JobEnrichment.score.asc().nullsfirst())
        elif sort_by == 'salary':
            if order == 'desc':
                query = query.order_by(Job.max_salary.desc().nullslast())
            else:
                query = query.order_by(Job.min_salary.asc().nullsfirst())
        elif sort_by == 'date':
            if order == 'desc':
                query = query.order_by(Job.reg_date.desc())
            else:
                query = query.order_by(Job.reg_date.asc())

        # ページネーション
        page = search_params.get('page', 1)
        per_page = search_params.get('per_page', 20)
        offset = (page - 1) * per_page

        # カウントクエリ（最適化）
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query)

        # データ取得クエリ
        results = await self.db.execute(
            query.offset(offset).limit(per_page)
        )

        return {
            'results': results.fetchall(),
            'total': total,
            'page': page,
            'per_page': per_page,
            'total_pages': (total + per_page - 1) // per_page
        }

    async def _apply_user_specific_optimization(
        self, query, user_id: str
    ):
        """ユーザー固有の最適化"""

        # ユーザープロファイルに基づく重み付け
        user_profile_subquery = (
            select(UserProfile.applied_pref_cds, UserProfile.applied_occupation_cd1s)
            .where(UserProfile.user_id == user_id)
        ).subquery()

        # 過去2週間の応募履歴を除外
        recent_applications_subquery = (
            select(UserAction.endcl_cd)
            .where(UserAction.user_id == user_id)
            .where(UserAction.action_type == 'applied')
            .where(UserAction.action_date >= func.current_date() - 14)
        ).subquery()

        query = query.where(
            ~Job.endcl_cd.in_(recent_applications_subquery)
        )

        return query

    async def get_optimized_job_recommendations(
        self, user_id: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """最適化された推薦求人取得"""

        # user_job_mappingから最新の推薦結果を取得
        recommendations_query = (
            select(
                UserJobMapping.job_id,
                UserJobMapping.personalized_score,
                UserJobMapping.rank_in_user,
                Job.application_name,
                Job.company_name,
                Job.salary,
                Job.pref_cd,
                Job.city_cd
            )
            .join(Job, UserJobMapping.job_id == Job.job_id)
            .where(UserJobMapping.user_id == user_id)
            .where(UserJobMapping.mapping_date == func.current_date())
            .where(UserJobMapping.is_selected == True)
            .order_by(UserJobMapping.rank_in_user)
            .limit(limit)
        )

        results = await self.db.execute(recommendations_query)
        return [dict(row._mapping) for row in results.fetchall()]
```

### 9.2 キャッシュ戦略

```python
# src/backend/app/core/cache.py
import redis
import json
import hashlib
from typing import Any, Optional, Dict, List
from functools import wraps
from datetime import timedelta
import asyncio

from .config import settings

class CacheManager:
    """キャッシュ管理クラス"""

    def __init__(self):
        self.redis_client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True
        ) if settings.REDIS_URL else None

        # キャッシュTTL設定
        self.cache_ttl = {
            'master_data': 3600,        # 1時間
            'job_search': 300,          # 5分
            'user_profile': 1800,       # 30分
            'recommendations': 3600,    # 1時間
            'system_metrics': 60,       # 1分
            'admin_stats': 300,         # 5分
        }

    def generate_cache_key(self, prefix: str, **kwargs) -> str:
        """キャッシュキー生成"""
        key_data = f"{prefix}:" + ":".join(f"{k}={v}" for k, v in sorted(kwargs.items()))
        return hashlib.md5(key_data.encode()).hexdigest()

    async def get(self, key: str) -> Optional[Any]:
        """キャッシュから取得"""
        if not self.redis_client:
            return None

        try:
            data = self.redis_client.get(key)
            if data:
                return json.loads(data)
        except Exception:
            pass
        return None

    async def set(
        self, key: str, value: Any, ttl: Optional[int] = None
    ) -> bool:
        """キャッシュに保存"""
        if not self.redis_client:
            return False

        try:
            data = json.dumps(value, ensure_ascii=False, default=str)
            if ttl:
                return self.redis_client.setex(key, ttl, data)
            else:
                return self.redis_client.set(key, data)
        except Exception:
            return False

    async def delete(self, key: str) -> bool:
        """キャッシュから削除"""
        if not self.redis_client:
            return False

        try:
            return bool(self.redis_client.delete(key))
        except Exception:
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """パターンマッチでキャッシュ削除"""
        if not self.redis_client:
            return 0

        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
        except Exception:
            pass
        return 0

cache_manager = CacheManager()

def cache_result(cache_type: str, ttl: Optional[int] = None):
    """結果キャッシュデコレータ"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # キャッシュキー生成
            cache_key = cache_manager.generate_cache_key(
                f"{cache_type}:{func.__name__}",
                **{str(i): str(arg) for i, arg in enumerate(args)},
                **kwargs
            )

            # キャッシュから取得を試行
            cached_result = await cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result

            # 関数実行
            result = await func(*args, **kwargs)

            # 結果をキャッシュに保存
            cache_ttl = ttl or cache_manager.cache_ttl.get(cache_type, 300)
            await cache_manager.set(cache_key, result, cache_ttl)

            return result
        return wrapper
    return decorator

# 使用例
@cache_result('master_data', ttl=3600)
async def get_prefectures_cached(db: Session) -> List[Dict[str, Any]]:
    """都道府県一覧（キャッシュ付き）"""
    query = select(PrefectureMaster).order_by(PrefectureMaster.pref_cd)
    results = await db.execute(query)
    return [row._asdict() for row in results.fetchall()]

@cache_result('job_search', ttl=300)
async def search_jobs_cached(
    search_params: Dict[str, Any], user_id: Optional[str] = None
) -> Dict[str, Any]:
    """求人検索（キャッシュ付き）"""
    # 実際の検索処理...
    pass
```

## 10. エラーハンドリング・ログ

### 10.1 統一エラーハンドリング

```python
# src/backend/app/core/exceptions.py
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import http_exception_handler
from pydantic import ValidationError
import logging
from typing import Union
import traceback

logger = logging.getLogger(__name__)

class CustomException(Exception):
    """カスタム例外基底クラス"""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = None,
        details: dict = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code or "INTERNAL_ERROR"
        self.details = details or {}
        super().__init__(self.message)

class ValidationException(CustomException):
    """バリデーション例外"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="VALIDATION_ERROR",
            details=details
        )

class NotFoundException(CustomException):
    """リソース未発見例外"""
    def __init__(self, resource: str, identifier: str = None):
        message = f"{resource}が見つかりません"
        if identifier:
            message += f": {identifier}"
        super().__init__(
            message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="RESOURCE_NOT_FOUND"
        )

class AuthenticationException(CustomException):
    """認証例外"""
    def __init__(self, message: str = "認証に失敗しました"):
        super().__init__(
            message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="AUTHENTICATION_FAILED"
        )

class AuthorizationException(CustomException):
    """認可例外"""
    def __init__(self, message: str = "権限がありません"):
        super().__init__(
            message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="AUTHORIZATION_FAILED"
        )

class BusinessLogicException(CustomException):
    """ビジネスロジック例外"""
    def __init__(self, message: str, error_code: str = "BUSINESS_LOGIC_ERROR"):
        super().__init__(
            message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code=error_code
        )

class ExternalServiceException(CustomException):
    """外部サービス例外"""
    def __init__(self, service: str, message: str = None):
        default_message = f"外部サービス({service})でエラーが発生しました"
        super().__init__(
            message or default_message,
            status_code=status.HTTP_502_BAD_GATEWAY,
            error_code="EXTERNAL_SERVICE_ERROR"
        )

async def custom_exception_handler(request: Request, exc: CustomException):
    """カスタム例外ハンドラー"""

    # エラーログ出力
    logger.error(
        f"Custom exception occurred: {exc.error_code} - {exc.message}",
        extra={
            "url": str(request.url),
            "method": request.method,
            "client_host": request.client.host,
            "error_code": exc.error_code,
            "status_code": exc.status_code,
            "details": exc.details
        }
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code,
            "details": exc.details,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

async def validation_exception_handler(request: Request, exc: ValidationError):
    """バリデーション例外ハンドラー"""

    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })

    logger.warning(
        f"Validation error occurred: {len(errors)} field(s)",
        extra={
            "url": str(request.url),
            "method": request.method,
            "validation_errors": errors
        }
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "入力データに不正があります",
            "error_code": "VALIDATION_ERROR",
            "errors": errors,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """一般例外ハンドラー"""

    # スタックトレース付きでエラーログ出力
    logger.error(
        f"Unexpected error occurred: {str(exc)}",
        extra={
            "url": str(request.url),
            "method": request.method,
            "client_host": request.client.host,
            "traceback": traceback.format_exc()
        }
    )

    # 本番環境では詳細なエラー情報を隠す
    if settings.ENVIRONMENT == "production":
        message = "システムエラーが発生しました"
        details = {}
    else:
        message = str(exc)
        details = {"traceback": traceback.format_exc()}

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": message,
            "error_code": "INTERNAL_SERVER_ERROR",
            "details": details,
            "timestamp": datetime.utcnow().isoformat()
        }
    )

def setup_exception_handlers(app):
    """例外ハンドラーのセットアップ"""

    app.add_exception_handler(CustomException, custom_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
```

### 10.2 構造化ログ

```python
# src/backend/app/core/logging_config.py
import logging
import logging.config
import json
import sys
from datetime import datetime
from typing import Dict, Any
import os

class StructuredFormatter(logging.Formatter):
    """構造化ログフォーマッター"""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # 追加情報があれば含める
        if hasattr(record, 'extra_data'):
            log_entry.update(record.extra_data)

        # リクエスト情報があれば含める
        for attr in ['url', 'method', 'client_host', 'user_id', 'request_id']:
            if hasattr(record, attr):
                log_entry[attr] = getattr(record, attr)

        # エラー情報があれば含める
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_entry, ensure_ascii=False)

class APILogFilter(logging.Filter):
    """API専用ログフィルター"""

    def filter(self, record: logging.LogRecord) -> bool:
        # ヘルスチェックのログは除外
        if hasattr(record, 'url') and '/health' in record.url:
            return False

        # 静的ファイルアクセスは除外
        if hasattr(record, 'url') and any(
            static in record.url for static in ['/static/', '/media/', '/favicon.ico']
        ):
            return False

        return True

def setup_logging():
    """ログ設定のセットアップ"""

    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_format = os.getenv('LOG_FORMAT', 'structured')

    if log_format == 'structured':
        formatter_class = StructuredFormatter
        format_string = None
    else:
        formatter_class = logging.Formatter
        format_string = (
            '%(asctime)s - %(name)s - %(levelname)s - '
            '[%(filename)s:%(lineno)d] - %(message)s'
        )

    logging_config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'structured': {
                '()': formatter_class,
                'format': format_string
            }
        },
        'filters': {
            'api_filter': {
                '()': APILogFilter
            }
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': log_level,
                'formatter': 'structured',
                'stream': sys.stdout
            },
            'file': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': log_level,
                'formatter': 'structured',
                'filename': '/var/log/api/app.log',
                'maxBytes': 10485760,  # 10MB
                'backupCount': 5
            },
            'api': {
                'class': 'logging.handlers.RotatingFileHandler',
                'level': 'INFO',
                'formatter': 'structured',
                'filename': '/var/log/api/api.log',
                'maxBytes': 10485760,  # 10MB
                'backupCount': 10,
                'filters': ['api_filter']
            }
        },
        'loggers': {
            'uvicorn': {
                'level': 'INFO',
                'handlers': ['console', 'file'],
                'propagate': False
            },
            'uvicorn.access': {
                'level': 'INFO',
                'handlers': ['api'],
                'propagate': False
            },
            'sqlalchemy.engine': {
                'level': 'WARNING',
                'handlers': ['file'],
                'propagate': False
            },
            'app': {
                'level': log_level,
                'handlers': ['console', 'file'],
                'propagate': False
            }
        },
        'root': {
            'level': log_level,
            'handlers': ['console', 'file']
        }
    }

    logging.config.dictConfig(logging_config)

class APILogger:
    """API専用ロガー"""

    def __init__(self, name: str = __name__):
        self.logger = logging.getLogger(name)

    def log_request(
        self,
        request_data: Dict[str, Any],
        user_id: str = None,
        request_id: str = None
    ):
        """リクエストログ"""
        extra_data = {
            'event_type': 'request',
            'request_data': request_data,
            'user_id': user_id,
            'request_id': request_id
        }
        self.logger.info("API request", extra={'extra_data': extra_data})

    def log_response(
        self,
        response_data: Dict[str, Any],
        status_code: int,
        processing_time: float,
        user_id: str = None,
        request_id: str = None
    ):
        """レスポンスログ"""
        extra_data = {
            'event_type': 'response',
            'status_code': status_code,
            'processing_time': processing_time,
            'response_size': len(str(response_data)),
            'user_id': user_id,
            'request_id': request_id
        }
        self.logger.info("API response", extra={'extra_data': extra_data})

    def log_business_event(
        self,
        event_name: str,
        event_data: Dict[str, Any],
        user_id: str = None
    ):
        """ビジネスイベントログ"""
        extra_data = {
            'event_type': 'business',
            'event_name': event_name,
            'event_data': event_data,
            'user_id': user_id
        }
        self.logger.info(f"Business event: {event_name}", extra={'extra_data': extra_data})

    def log_security_event(
        self,
        event_name: str,
        severity: str,
        client_ip: str,
        event_data: Dict[str, Any] = None
    ):
        """セキュリティイベントログ"""
        extra_data = {
            'event_type': 'security',
            'event_name': event_name,
            'severity': severity,
            'client_ip': client_ip,
            'event_data': event_data or {}
        }

        if severity == 'critical':
            self.logger.critical(f"Security event: {event_name}", extra={'extra_data': extra_data})
        elif severity == 'high':
            self.logger.error(f"Security event: {event_name}", extra={'extra_data': extra_data})
        else:
            self.logger.warning(f"Security event: {event_name}", extra={'extra_data': extra_data})

# グローバルロガーインスタンス
api_logger = APILogger('api')
```

## 11. デプロイメント・運用

### 11.1 Docker設定

```dockerfile
# Dockerfile (Backend)
FROM python:3.11-slim

# システムパッケージのインストール
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ワーキングディレクトリの設定
WORKDIR /app

# 依存関係のインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードのコピー
COPY src/backend/app/ ./app/

# 非rootユーザーの作成
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# サーバー起動
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/jobmatching
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - ENVIRONMENT=production
    depends_on:
      - db
      - redis
    volumes:
      - ./logs:/var/log/api
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=jobmatching
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/ssl/certs
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

### 11.2 Nginx設定

```nginx
# nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server backend:8000;
    }

    # レート制限設定
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=auth:10m rate=5r/m;

    server {
        listen 80;
        server_name api.jobmatching.local;

        # HTTPSへのリダイレクト
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name api.jobmatching.local;

        # SSL設定
        ssl_certificate /etc/ssl/certs/server.crt;
        ssl_certificate_key /etc/ssl/certs/server.key;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        # セキュリティヘッダー
        add_header X-Content-Type-Options nosniff;
        add_header X-Frame-Options DENY;
        add_header X-XSS-Protection "1; mode=block";
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";

        # API エンドポイント
        location /api/ {
            limit_req zone=api burst=20 nodelay;

            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            # タイムアウト設定
            proxy_read_timeout 60s;
            proxy_connect_timeout 10s;
            proxy_send_timeout 30s;
        }

        # 認証エンドポイントの特別制限
        location /api/v1/auth/ {
            limit_req zone=auth burst=5 nodelay;

            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # 管理画面のIP制限
        location /api/v1/admin/ {
            allow 192.168.1.0/24;
            allow 10.0.0.0/8;
            deny all;

            limit_req zone=api burst=10 nodelay;

            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # ヘルスチェック
        location /health {
            access_log off;
            proxy_pass http://backend;
        }

        # 静的ファイル
        location /static/ {
            alias /app/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
}
```

## 12. まとめ

この Web API実装仕様は以下の要件を満たします：

### 12.1 機能要件
- **管理画面API**: ダッシュボード統計、バッチ処理監視、ユーザー管理
- **モニタリングAPI**: システムメトリクス、パフォーマンス監視、アラート管理
- **求人API**: 検索、詳細取得、スコア確認、類似求人
- **ユーザーAPI**: プロファイル管理、応募履歴、推薦求人
- **データ管理API**: マスターデータ、配信設定

### 12.2 技術要件
- **FastAPI + Pydantic v2**: 高性能API実装とデータバリデーション
- **Next.js 14 App Router**: モダンフロントエンドとの連携
- **PostgreSQL + Redis**: 高性能データベースとキャッシュ
- **JWT認証**: セキュアな認証・認可システム

### 12.3 非機能要件
- **セキュリティ**: レート制限、SQLインジェクション対策、セキュリティヘッダー
- **パフォーマンス**: クエリ最適化、キャッシュ戦略、並列処理
- **監視・ログ**: 構造化ログ、エラーハンドリング、メトリクス収集
- **運用**: Docker化、Nginx設定、ヘルスチェック

### 12.4 データモデル整合性
- **完全準拠**: `data-model.md` v2.0.0のテーブル構造
- **スコアリング統合**: `scoring-algorithm-spec.md`のアルゴリズム活用
- **バッチ連携**: `batch-system-spec.md`との整合性保証

この仕様に基づいて段階的に実装を進めることで、スケーラブルで保守性の高いWeb APIシステムを構築できます。