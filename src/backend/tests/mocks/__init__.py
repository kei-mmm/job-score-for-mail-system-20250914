"""
テスト用モックサービス
"""

from .mock_openai import app as openai_mock_app
from .mock_email import MockEmailService, app as email_mock_app

__all__ = ['openai_mock_app', 'email_mock_app', 'MockEmailService']