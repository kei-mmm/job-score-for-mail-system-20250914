"""
データベースモデル基底クラス
共通フィールドとベース機能を提供
"""

from sqlalchemy import Column, DateTime, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class BaseModel(Base):
    """基底モデルクラス"""
    __abstract__ = True

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="作成日時"
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="更新日時"
    )

class TimestampMixin:
    """タイムスタンプ関連の共通メソッド"""

    def to_dict(self):
        """モデルインスタンスを辞書に変換"""
        return {
            column.name: getattr(self, column.name)
            for column in self.__table__.columns
        }

    def update_from_dict(self, data: dict):
        """辞書からモデルインスタンスを更新"""
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)