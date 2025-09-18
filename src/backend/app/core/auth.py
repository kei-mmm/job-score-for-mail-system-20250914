"""
JWT認証システム
RS256アルゴリズムによる安全なJWT実装
"""

import jwt
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException, status
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class TokenData(BaseModel):
    """トークンデータ"""
    user_id: str
    email: str
    role: str = "user"
    exp: datetime


class JWTManager:
    """JWT管理クラス"""

    def __init__(self):
        self.algorithm = "RS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 7

        # RSA鍵ペア生成（本番では環境変数から読み込み）
        self.private_key, self.public_key = self._generate_key_pair()

    def _generate_key_pair(self):
        """RSA鍵ペア生成"""
        try:
            # 秘密鍵生成
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )

            # 秘密鍵をPEM形式で取得
            private_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )

            # 公開鍵をPEM形式で取得
            public_key = private_key.public_key()
            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )

            logger.info("RSA鍵ペア生成完了")
            return private_pem, public_pem

        except Exception as e:
            logger.error(f"RSA鍵ペア生成エラー: {e}")
            raise

    def create_access_token(self, user_id: str, email: str, role: str = "user") -> str:
        """アクセストークン生成"""
        try:
            # 有効期限設定
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)

            # ペイロード作成
            payload = {
                "user_id": user_id,
                "email": email,
                "role": role,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "access"
            }

            # JWT生成
            token = jwt.encode(payload, self.private_key, algorithm=self.algorithm)

            logger.debug(f"アクセストークン生成: user_id={user_id}")
            return token

        except Exception as e:
            logger.error(f"アクセストークン生成エラー: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="トークン生成に失敗しました"
            )

    def create_refresh_token(self, user_id: str, email: str) -> str:
        """リフレッシュトークン生成"""
        try:
            # 有効期限設定（7日）
            expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)

            # ペイロード作成
            payload = {
                "user_id": user_id,
                "email": email,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "refresh"
            }

            # JWT生成
            token = jwt.encode(payload, self.private_key, algorithm=self.algorithm)

            logger.debug(f"リフレッシュトークン生成: user_id={user_id}")
            return token

        except Exception as e:
            logger.error(f"リフレッシュトークン生成エラー: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="リフレッシュトークン生成に失敗しました"
            )

    def verify_token(self, token: str) -> TokenData:
        """トークン検証"""
        try:
            # JWT デコード・検証
            payload = jwt.decode(
                token,
                self.public_key,
                algorithms=[self.algorithm],
                options={"require": ["exp", "iat", "user_id", "email"]}
            )

            # トークンタイプ確認
            token_type = payload.get("type", "access")
            if token_type != "access":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="無効なトークンタイプです"
                )

            # TokenDataオブジェクト作成
            token_data = TokenData(
                user_id=payload["user_id"],
                email=payload["email"],
                role=payload.get("role", "user"),
                exp=datetime.fromtimestamp(payload["exp"])
            )

            logger.debug(f"トークン検証成功: user_id={token_data.user_id}")
            return token_data

        except jwt.ExpiredSignatureError:
            logger.warning("期限切れトークン")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="トークンの有効期限が切れています",
                headers={"WWW-Authenticate": "Bearer"}
            )
        except jwt.InvalidTokenError as e:
            logger.warning(f"無効なトークン: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="無効なトークンです",
                headers={"WWW-Authenticate": "Bearer"}
            )
        except Exception as e:
            logger.error(f"トークン検証エラー: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="認証に失敗しました",
                headers={"WWW-Authenticate": "Bearer"}
            )

    def verify_refresh_token(self, token: str) -> Dict[str, Any]:
        """リフレッシュトークン検証"""
        try:
            # JWT デコード・検証
            payload = jwt.decode(
                token,
                self.public_key,
                algorithms=[self.algorithm]
            )

            # トークンタイプ確認
            token_type = payload.get("type", "access")
            if token_type != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="無効なリフレッシュトークンです"
                )

            return {
                "user_id": payload["user_id"],
                "email": payload["email"]
            }

        except jwt.ExpiredSignatureError:
            logger.warning("期限切れリフレッシュトークン")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="リフレッシュトークンの有効期限が切れています"
            )
        except jwt.InvalidTokenError as e:
            logger.warning(f"無効なリフレッシュトークン: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="無効なリフレッシュトークンです"
            )


# グローバルJWTマネージャーインスタンス
jwt_manager = JWTManager()


def get_current_user_from_token(token: str) -> TokenData:
    """トークンから現在のユーザー情報を取得"""
    return jwt_manager.verify_token(token)


def create_token_pair(user_id: str, email: str, role: str = "user") -> Dict[str, str]:
    """アクセストークンとリフレッシュトークンのペア生成"""
    return {
        "access_token": jwt_manager.create_access_token(user_id, email, role),
        "refresh_token": jwt_manager.create_refresh_token(user_id, email),
        "token_type": "bearer"
    }


def refresh_access_token(refresh_token: str) -> Dict[str, str]:
    """リフレッシュトークンからアクセストークンを再生成"""
    # リフレッシュトークン検証
    token_data = jwt_manager.verify_refresh_token(refresh_token)

    # 新しいアクセストークン生成
    new_access_token = jwt_manager.create_access_token(
        token_data["user_id"],
        token_data["email"]
    )

    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }