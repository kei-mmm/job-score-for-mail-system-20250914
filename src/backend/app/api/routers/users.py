"""
ユーザー管理API エンドポイント
ユーザー情報、プロファイル、行動履歴の管理
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from uuid import UUID

from app.core.database import get_db
from app.core.auth import create_token_pair, refresh_access_token
from app.models.user import Users, UserProfiles, UserActions
from app.schemas.user import (
    UserResponse, UserCreate, UserUpdate, UserProfileResponse,
    UserActionResponse, UserSearchParams, UserListResponse,
    UserStatisticsResponse, LoginRequest, LoginResponse,
    RefreshTokenRequest, RefreshTokenResponse
)
from app.services.user_service import UserService

router = APIRouter()


# 認証エンドポイント
@router.post("/auth/login", response_model=LoginResponse, tags=["認証"])
async def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    ユーザーログイン
    メールアドレスとパスワードでJWTトークンを生成
    """
    try:
        user_service = UserService(db)

        # 認証実行（セキュリティホール修正済み）
        user = await user_service.authenticate_user(login_data.email, login_data.password)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="メールアドレスまたはパスワードが正しくありません"
            )

        # JWT トークンペア生成
        tokens = create_token_pair(
            user_id=str(user.user_id),
            email=user.email,
            role="user"
        )

        # UserResponse作成
        user_response = UserResponse(
            user_id=user.user_id,
            email=user.email,
            age_range=user.age_range,
            gender=user.gender,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login_at=None,
            total_applications=0,
            last_application_at=None,
            profile_updated_at=None
        )

        return LoginResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            user=user_response
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="ログイン処理でエラーが発生しました"
        )


@router.post("/auth/refresh", response_model=RefreshTokenResponse, tags=["認証"])
async def refresh_token(
    refresh_data: RefreshTokenRequest
):
    """
    アクセストークン更新
    リフレッシュトークンから新しいアクセストークンを生成
    """
    try:
        tokens = refresh_access_token(refresh_data.refresh_token)

        return RefreshTokenResponse(
            access_token=tokens["access_token"],
            token_type=tokens["token_type"]
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="トークン更新でエラーが発生しました"
        )


@router.post("/auth/logout", tags=["認証"])
async def logout():
    """
    ログアウト
    クライアント側でトークンを削除することを推奨
    """
    return {"message": "ログアウトしました。トークンをクライアント側で削除してください。"}


@router.get("/", response_model=UserListResponse)
async def get_users(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(20, ge=1, le=100, description="取得件数上限"),
    search: Optional[str] = Query(None, description="検索キーワード（メールアドレス）"),
    is_active: Optional[bool] = Query(None, description="アクティブユーザーフィルター"),
    registration_start: Optional[date] = Query(None, description="登録日開始"),
    registration_end: Optional[date] = Query(None, description="登録日終了"),
    order_by: str = Query("registration_date", description="ソート項目"),
    order_direction: str = Query("desc", regex="^(asc|desc)$", description="ソート方向"),
    db: Session = Depends(get_db)
):
    """
    ユーザー一覧取得

    - **skip**: ページネーション用スキップ件数
    - **limit**: 1ページあたりの件数 (最大100件)
    - **search**: メールアドレスでの部分一致検索
    - **is_active**: アクティブフラグフィルター
    - **registration_start/end**: 登録日期間フィルター
    """

    query = db.query(Users)

    # フィルター適用
    if search:
        query = query.filter(Users.email.contains(search))

    if is_active is not None:
        query = query.filter(Users.is_active == is_active)

    if registration_start:
        query = query.filter(Users.registration_date >= registration_start)

    if registration_end:
        query = query.filter(Users.registration_date <= registration_end)

    # ソート
    if order_by == "email":
        order_column = Users.email
    elif order_by == "registration_date":
        order_column = Users.registration_date
    elif order_by == "last_login":
        order_column = Users.last_login_date
    else:
        order_column = Users.registration_date

    if order_direction == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())

    # 件数取得
    total = query.count()

    # ページネーション
    users = query.offset(skip).limit(limit).all()

    return UserListResponse(
        users=[UserResponse.from_orm(user) for user in users],
        total=total,
        skip=skip,
        limit=limit,
        has_more=(skip + limit) < total
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """
    ユーザー詳細取得

    指定されたユーザーIDの詳細情報を取得
    """
    user = db.query(Users).filter(Users.user_id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ユーザーID {user_id} が見つかりません"
        )

    return UserResponse.from_orm(user)


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    ユーザー作成

    新規ユーザーアカウントを作成
    """
    # メールアドレス重複チェック
    existing_user = db.query(Users).filter(Users.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"メールアドレス {user_data.email} は既に使用されています"
        )

    # ユーザー作成
    user = Users(
        **user_data.dict(),
        registration_date=datetime.now(),
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return UserResponse.from_orm(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: Session = Depends(get_db)
):
    """
    ユーザー更新

    既存ユーザー情報を更新
    """
    user = db.query(Users).filter(Users.user_id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ユーザーID {user_id} が見つかりません"
        )

    # フィールド更新
    update_data = user_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return UserResponse.from_orm(user)


@router.delete("/{user_id}")
async def deactivate_user(
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """
    ユーザー無効化

    ユーザーアカウントを無効化（is_active=False）
    """
    user = db.query(Users).filter(Users.user_id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ユーザーID {user_id} が見つかりません"
        )

    user.is_active = False
    db.commit()

    return {"message": f"ユーザーID {user_id} を無効化しました"}


@router.get("/{user_id}/profile", response_model=UserProfileResponse)
async def get_user_profile(
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """
    ユーザープロファイル取得

    応募履歴に基づくユーザーの好み・行動パターン
    """
    profile = db.query(UserProfiles).filter(UserProfiles.user_id == user_id).first()

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ユーザーID {user_id} のプロファイルが見つかりません"
        )

    return UserProfileResponse.from_orm(profile)


@router.get("/{user_id}/actions", response_model=List[UserActionResponse])
async def get_user_actions(
    user_id: UUID,
    action_type: Optional[str] = Query(None, description="アクション種別フィルター"),
    limit: int = Query(50, ge=1, le=200, description="取得件数上限"),
    days: int = Query(30, ge=1, le=365, description="過去何日分を取得するか"),
    db: Session = Depends(get_db)
):
    """
    ユーザー行動履歴取得

    指定されたユーザーの行動履歴を取得
    """
    from datetime import timedelta

    query = db.query(UserActions).filter(UserActions.user_id == user_id)

    # アクション種別フィルター
    if action_type:
        query = query.filter(UserActions.action_type == action_type)

    # 期間フィルター
    since_date = datetime.now() - timedelta(days=days)
    query = query.filter(UserActions.action_date >= since_date)

    # 日時降順でソート
    actions = query.order_by(UserActions.action_date.desc()).limit(limit).all()

    return [UserActionResponse.from_orm(action) for action in actions]


@router.get("/{user_id}/statistics")
async def get_user_statistics(
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """
    ユーザー統計情報取得

    応募数、閲覧数、お気に入り数などの統計
    """
    from sqlalchemy import func

    # ユーザー存在確認
    user = db.query(Users).filter(Users.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ユーザーID {user_id} が見つかりません"
        )

    # アクション種別統計
    action_stats = db.query(
        UserActions.action_type,
        func.count(UserActions.action_id).label('count')
    ).filter(UserActions.user_id == user_id).group_by(
        UserActions.action_type
    ).all()

    # 月別アクション統計（過去12ヶ月）
    monthly_stats = db.query(
        func.date_trunc('month', UserActions.action_date).label('month'),
        func.count(UserActions.action_id).label('count')
    ).filter(
        UserActions.user_id == user_id,
        UserActions.action_date >= datetime.now() - timedelta(days=365)
    ).group_by(
        func.date_trunc('month', UserActions.action_date)
    ).order_by(
        func.date_trunc('month', UserActions.action_date)
    ).all()

    # 最近のアクティビティ
    last_action = db.query(UserActions).filter(
        UserActions.user_id == user_id
    ).order_by(UserActions.action_date.desc()).first()

    return {
        "user_id": str(user_id),
        "registration_date": user.registration_date,
        "is_active": user.is_active,
        "action_summary": {
            stat.action_type: stat.count for stat in action_stats
        },
        "monthly_activity": [
            {
                "month": stat.month.strftime('%Y-%m'),
                "count": stat.count
            }
            for stat in monthly_stats
        ],
        "last_activity": {
            "action_date": last_action.action_date if last_action else None,
            "action_type": last_action.action_type if last_action else None
        },
        "total_actions": sum(stat.count for stat in action_stats),
        "generated_at": datetime.now()
    }


@router.get("/search/advanced", response_model=UserListResponse)
async def advanced_user_search(
    params: UserSearchParams = Depends(),
    db: Session = Depends(get_db)
):
    """
    高度なユーザー検索

    複合条件でのユーザー検索
    """
    query = db.query(Users)

    # 検索条件適用
    if params.email_keyword:
        query = query.filter(Users.email.contains(params.email_keyword))

    if params.is_active is not None:
        query = query.filter(Users.is_active == params.is_active)

    if params.registration_start:
        query = query.filter(Users.registration_date >= params.registration_start)

    if params.registration_end:
        query = query.filter(Users.registration_date <= params.registration_end)

    if params.last_login_start:
        query = query.filter(Users.last_login_date >= params.last_login_start)

    if params.last_login_end:
        query = query.filter(Users.last_login_date <= params.last_login_end)

    if params.has_profile is not None:
        if params.has_profile:
            query = query.filter(Users.user_id.in_(
                db.query(UserProfiles.user_id).distinct()
            ))
        else:
            query = query.filter(~Users.user_id.in_(
                db.query(UserProfiles.user_id).distinct()
            ))

    # ソート
    if params.sort_by == "email":
        order_column = Users.email
    elif params.sort_by == "registration_date":
        order_column = Users.registration_date
    elif params.sort_by == "last_login":
        order_column = Users.last_login_date
    else:
        order_column = Users.registration_date

    if params.sort_order == "asc":
        query = query.order_by(order_column.asc())
    else:
        query = query.order_by(order_column.desc())

    # ページネーション
    total = query.count()
    users = query.offset(params.skip).limit(params.limit).all()

    return UserListResponse(
        users=[UserResponse.from_orm(user) for user in users],
        total=total,
        skip=params.skip,
        limit=params.limit,
        has_more=(params.skip + params.limit) < total
    )


@router.get("/statistics/overview")
async def get_users_overview(
    db: Session = Depends(get_db)
):
    """
    ユーザー全体統計

    ユーザー基本統計とアクティビティサマリー
    """
    from sqlalchemy import func
    from datetime import timedelta

    # 基本統計
    total_users = db.query(Users).count()
    active_users = db.query(Users).filter(Users.is_active == True).count()

    # 登録者数推移（過去7日）
    recent_registrations = []
    for i in range(7):
        target_date = (datetime.now() - timedelta(days=i)).date()
        count = db.query(Users).filter(
            func.date(Users.registration_date) == target_date
        ).count()
        recent_registrations.append({
            "date": target_date.strftime('%Y-%m-%d'),
            "count": count
        })

    # アクティブユーザー（過去30日にアクションがあるユーザー）
    thirty_days_ago = datetime.now() - timedelta(days=30)
    active_user_ids = db.query(UserActions.user_id).filter(
        UserActions.action_date >= thirty_days_ago
    ).distinct().subquery()

    monthly_active_users = db.query(Users).filter(
        Users.user_id.in_(active_user_ids)
    ).count()

    # プロファイル作成率
    users_with_profile = db.query(UserProfiles).distinct(UserProfiles.user_id).count()
    profile_completion_rate = (users_with_profile / total_users * 100) if total_users > 0 else 0

    return {
        "basic_stats": {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": total_users - active_users,
            "monthly_active_users": monthly_active_users,
            "profile_completion_rate": round(profile_completion_rate, 2)
        },
        "recent_registrations": list(reversed(recent_registrations)),  # 古い順に
        "activity_summary": {
            "users_with_actions_30d": monthly_active_users,
            "avg_actions_per_user": 0,  # 要計算
            "most_common_action": "viewed"  # 要計算
        },
        "generated_at": datetime.now()
    }