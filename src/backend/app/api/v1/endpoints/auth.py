"""
認証関連エンドポイント
ユーザー登録、ログイン、トークン管理
"""

from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.core.database import get_db
from app.core.security import security_manager, get_current_user
from app.models.user import Users
from app.services.user_service import UserService
from app.schemas.user import UserCreate, UserResponse, LoginRequest, TokenResponse

router = APIRouter()
security = HTTPBearer()

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    age_range: str = None
    gender: str = None

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

@router.post("/register", response_model=UserResponse)
async def register(
    user_data: RegisterRequest,
    db: Session = Depends(get_db)
):
    """ユーザー登録"""
    user_service = UserService(db)

    # メールアドレスの重複チェック
    existing_user = await user_service.get_user_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="このメールアドレスは既に登録されています"
        )

    # パスワード強度チェック
    from app.core.security import SecurityUtils
    password_validation = SecurityUtils.validate_password_strength(user_data.password)
    if not password_validation["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"パスワードが要件を満たしていません: {', '.join(password_validation['errors'])}"
        )

    # ユーザー作成
    user_create = UserCreate(
        email=user_data.email,
        password=user_data.password,
        age_range=user_data.age_range,
        gender=user_data.gender
    )

    user = await user_service.create_user(user_create)
    return user

@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """ユーザーログイン"""
    user_service = UserService(db)

    # ユーザー認証
    user = await user_service.authenticate_user(login_data.email, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="メールアドレスまたはパスワードが正しくありません"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="アカウントが無効になっています"
        )

    # アクセストークン生成
    access_token = security_manager.create_access_token(
        data={"sub": str(user.user_id), "email": user.email, "role": "user"}
    )

    return LoginResponse(
        access_token=access_token,
        user=UserResponse.from_orm(user)
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db)
):
    """リフレッシュトークンでアクセストークンを更新"""
    try:
        payload = security_manager.verify_refresh_token(refresh_token)
        user_id = payload.get("sub")
        email = payload.get("email")

        if not user_id or not email:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="無効なリフレッシュトークンです"
            )

        # 新しいアクセストークン生成
        access_token = security_manager.create_access_token(
            data={"sub": user_id, "email": email, "role": "user"}
        )

        return TokenResponse(access_token=access_token)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="リフレッシュトークンの検証に失敗しました"
        )

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: Users = Depends(get_current_user)
):
    """現在のユーザー情報取得"""
    return UserResponse.from_orm(current_user)

@router.post("/logout")
async def logout():
    """ログアウト"""
    # JWT はステートレスなので、クライアント側でトークンを削除
    return {"message": "ログアウトしました"}

@router.post("/change-password")
async def change_password(
    current_password: str,
    new_password: str,
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """パスワード変更"""
    user_service = UserService(db)

    # 現在のパスワード確認
    if not security_manager.verify_password(current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="現在のパスワードが正しくありません"
        )

    # 新しいパスワードの強度チェック
    from app.core.security import SecurityUtils
    password_validation = SecurityUtils.validate_password_strength(new_password)
    if not password_validation["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"新しいパスワードが要件を満たしていません: {', '.join(password_validation['errors'])}"
        )

    # パスワード更新
    await user_service.update_password(current_user.user_id, new_password)

    return {"message": "パスワードを変更しました"}

@router.post("/deactivate")
async def deactivate_account(
    current_user: Users = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """アカウント無効化"""
    user_service = UserService(db)

    await user_service.deactivate_user(current_user.user_id)

    return {"message": "アカウントを無効化しました"}