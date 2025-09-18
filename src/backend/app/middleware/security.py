"""
セキュリティミドルウェア
OWASPセキュリティヘッダー、レート制限、CORS設定
"""

import time
import logging
from collections import defaultdict, deque
from typing import Dict, Optional
from fastapi import Request, Response, HTTPException, status
from fastapi.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
import asyncio

from app.core.logging import get_logger, create_request_context, clear_context, log_security_event
from app.core.monitoring import record_request_metrics
from app.core.security import check_request_security, initialize_security_systems

logger = get_logger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    OWASPセキュリティヘッダーミドルウェア
    """

    def __init__(self, app):
        super().__init__(app)
        self.security_headers = {
            # XSS Protection
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",

            # HTTPS Enforcement
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload",

            # Content Security Policy
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "connect-src 'self'; "
                "font-src 'self'; "
                "object-src 'none'; "
                "media-src 'self'; "
                "frame-src 'none'"
            ),

            # Referrer Policy
            "Referrer-Policy": "strict-origin-when-cross-origin",

            # Permissions Policy
            "Permissions-Policy": (
                "camera=(), "
                "microphone=(), "
                "geolocation=(), "
                "payment=(), "
                "usb=(), "
                "bluetooth=()"
            )
        }

    async def dispatch(self, request: Request, call_next):
        try:
            # リクエスト処理
            response = await call_next(request)

            # セキュリティヘッダー追加
            for header_name, header_value in self.security_headers.items():
                response.headers[header_name] = header_value

            # API固有ヘッダー
            response.headers["X-API-Version"] = "1.0"
            response.headers["X-Response-Time"] = str(int(time.time() * 1000))

            return response

        except Exception as e:
            logger.error("セキュリティヘッダーミドルウェアエラー",
                        error=str(e),
                        path=str(request.url.path),
                        method=request.method,
                        exc_info=True)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"}
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    レート制限ミドルウェア
    IPアドレス別のリクエスト制限
    """

    def __init__(self, app, requests_per_minute: int = 100):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # 60秒間

        # IPアドレス別のリクエスト履歴
        self.request_history: Dict[str, deque] = defaultdict(deque)

        # クリーンアップタスク開始
        asyncio.create_task(self._cleanup_old_requests())

    def _get_client_ip(self, request: Request) -> str:
        """クライアントIPアドレス取得"""
        # プロキシ経由の場合
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        # Real IP ヘッダー
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # 直接接続
        return request.client.host if request.client else "unknown"

    def _is_rate_limited(self, client_ip: str) -> bool:
        """レート制限チェック"""
        current_time = time.time()
        client_requests = self.request_history[client_ip]

        # 現在の時刻をウィンドウの終端とする
        window_start = current_time - self.window_size

        # ウィンドウ外の古いリクエストを削除
        while client_requests and client_requests[0] < window_start:
            client_requests.popleft()

        # ウィンドウ内のリクエスト数をチェック
        if len(client_requests) >= self.requests_per_minute:
            return True

        # 新しいリクエストを記録
        client_requests.append(current_time)
        return False

    async def dispatch(self, request: Request, call_next):
        try:
            # ヘルスチェックはレート制限対象外
            if request.url.path in ["/health", "/docs", "/openapi.json"]:
                return await call_next(request)

            client_ip = self._get_client_ip(request)

            # セキュリティ強化チェック
            request_data = {
                "source_ip": client_ip,
                "endpoint": str(request.url.path),
                "method": request.method,
                "user_agent": request.headers.get("User-Agent", ""),
                "url": str(request.url),
                "headers": dict(request.headers)
            }

            security_result = check_request_security(request_data)
            if not security_result["allowed"]:
                log_security_event(
                    event_type="security_blocked",
                    ip_address=client_ip,
                    details={
                        "path": str(request.url.path),
                        "method": request.method,
                        "reasons": security_result["reasons"],
                        "actions": security_result["actions"],
                        "risk_score": security_result["risk_score"]
                    }
                )

                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={
                        "detail": "リクエストがセキュリティポリシーにより拒否されました",
                        "security_code": "SEC001"
                    }
                )

            # 既存のレート制限チェック
            if self._is_rate_limited(client_ip):
                log_security_event(
                    event_type="rate_limit_exceeded",
                    ip_address=client_ip,
                    details={
                        "path": str(request.url.path),
                        "method": request.method,
                        "limit": self.requests_per_minute
                    }
                )

                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "detail": "リクエスト数が制限を超えています",
                        "retry_after": 60
                    },
                    headers={
                        "Retry-After": "60",
                        "X-RateLimit-Limit": str(self.requests_per_minute),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(int(time.time()) + 60)
                    }
                )

            # リクエスト処理
            response = await call_next(request)

            # レート制限情報をヘッダーに追加
            client_requests = self.request_history[client_ip]
            remaining = max(0, self.requests_per_minute - len(client_requests))

            response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["X-RateLimit-Reset"] = str(int(time.time()) + 60)

            return response

        except Exception as e:
            logger.error(f"レート制限ミドルウェアエラー: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"}
            )

    async def _cleanup_old_requests(self):
        """古いリクエスト履歴の定期クリーンアップ"""
        while True:
            try:
                await asyncio.sleep(300)  # 5分ごとにクリーンアップ

                current_time = time.time()
                cleanup_threshold = current_time - (self.window_size * 2)

                # 古いエントリをクリーンアップ
                ips_to_remove = []
                for ip, requests in self.request_history.items():
                    # 古いリクエストを削除
                    while requests and requests[0] < cleanup_threshold:
                        requests.popleft()

                    # 空になったエントリを削除リストに追加
                    if not requests:
                        ips_to_remove.append(ip)

                # 空のエントリを削除
                for ip in ips_to_remove:
                    del self.request_history[ip]

                logger.debug(f"レート制限履歴クリーンアップ: {len(ips_to_remove)}件削除")

            except Exception as e:
                logger.error(f"レート制限クリーンアップエラー: {e}")


class CSRFProtectionMiddleware(BaseHTTPMiddleware):
    """
    CSRF攻撃防止ミドルウェア
    """

    def __init__(self, app):
        super().__init__(app)
        self.safe_methods = {"GET", "HEAD", "OPTIONS", "TRACE"}

    async def dispatch(self, request: Request, call_next):
        try:
            # 安全なメソッドはCSRFチェック不要
            if request.method in self.safe_methods:
                return await call_next(request)

            # 認証エンドポイントはCSRFチェック不要（JWT使用）
            if request.url.path.startswith("/api/v1/users/auth/"):
                return await call_next(request)

            # Origin ヘッダーチェック
            origin = request.headers.get("Origin")
            host = request.headers.get("Host")

            if origin and host:
                # 同一オリジンチェック
                if not origin.endswith(f"://{host}"):
                    log_security_event(
                        event_type="csrf_attack_detected",
                        ip_address=request.client.host if request.client else "unknown",
                        details={
                            "origin": origin,
                            "host": host,
                            "path": str(request.url.path),
                            "method": request.method
                        }
                    )
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={"detail": "CSRF攻撃が検出されました"}
                    )

            return await call_next(request)

        except Exception as e:
            logger.error(f"CSRF保護ミドルウェアエラー: {e}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"}
            )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    リクエストログミドルウェア
    """

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        client_ip = request.client.host if request.client else "unknown"

        try:
            # リクエスト開始ログ
            logger.info(
                f"リクエスト開始: {request.method} {request.url.path}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "client_ip": client_ip,
                    "user_agent": request.headers.get("User-Agent", ""),
                    "start_time": start_time
                }
            )

            # リクエスト処理
            response = await call_next(request)

            # 処理時間計算
            process_time = time.time() - start_time

            # レスポンスログ
            logger.info(
                f"リクエスト完了: {request.method} {request.url.path} - {response.status_code}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "process_time": process_time,
                    "client_ip": client_ip
                }
            )

            # レスポンス時間ヘッダー追加
            response.headers["X-Process-Time"] = str(process_time)

            # メトリクス記録
            record_request_metrics(request.method, request.url.path, response.status_code, process_time)

            return response

        except Exception as e:
            process_time = time.time() - start_time

            logger.error(
                f"リクエストエラー: {request.method} {request.url.path}",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "process_time": process_time,
                    "client_ip": client_ip
                }
            )

            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "Internal server error"}
            )


def get_security_middleware_config():
    """セキュリティミドルウェア設定取得"""
    return {
        "rate_limit": {
            "requests_per_minute": 100,
            "enabled": True
        },
        "security_headers": {
            "enabled": True
        },
        "csrf_protection": {
            "enabled": True
        },
        "request_logging": {
            "enabled": True
        }
    }