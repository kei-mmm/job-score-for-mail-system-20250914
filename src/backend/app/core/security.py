"""
セキュリティ強化機能
追加のセキュリティレイヤーとアクセス制御

実装機能:
- IPホワイトリスト/ブラックリスト
- 動的レート制限
- 侵入検知システム (IDS)
- セキュリティアラート
- アクセス制御 (RBAC)
- セッション管理
- セキュリティログ分析
- JWT認証、パスワードハッシュ化（既存機能）
"""

import hashlib
import ipaddress
import time
import hmac
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple, Set
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import threading

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends

from app.core.logging import get_logger, log_security_event, log_error_with_context

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import settings

# パスワードハッシュ化コンテキスト
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT認証スキーム
security = HTTPBearer()

class SecurityManager:
    """セキュリティ管理クラス"""

    def __init__(self):
        self.secret_key = settings.SECRET_KEY
        self.algorithm = settings.ALGORITHM
        self.access_token_expire_minutes = settings.ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_token_expire_days = settings.REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """アクセストークン生成"""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        })

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def create_refresh_token(self, data: Dict[str, Any]) -> str:
        """リフレッシュトークン生成"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)

        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        })

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def verify_token(self, token: str) -> Dict[str, Any]:
        """トークン検証"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            # トークンタイプチェック
            token_type = payload.get("type")
            if token_type != "access":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token type"
                )

            return payload

        except JWTError as e:
            logger.error(f"JWT verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )

    def verify_refresh_token(self, token: str) -> Dict[str, Any]:
        """リフレッシュトークン検証"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            # トークンタイプチェック
            token_type = payload.get("type")
            if token_type != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token"
                )

            return payload

        except JWTError as e:
            logger.error(f"Refresh token verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate refresh token"
            )

    @staticmethod
    def hash_password(password: str) -> str:
        """パスワードハッシュ化"""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """パスワード検証"""
        return pwd_context.verify(plain_password, hashed_password)

# グローバルセキュリティマネージャー
security_manager = SecurityManager()

# 権限管理
class PermissionManager:
    """権限管理クラス"""

    # 権限定義
    PERMISSIONS = {
        'user': [
            'read:profile',
            'update:profile',
            'read:jobs',
            'create:application',
            'read:recommendations'
        ],
        'admin': [
            'read:all_users',
            'update:all_users',
            'read:system_stats',
            'manage:batch_jobs',
            'read:all_jobs',
            'create:jobs',
            'update:jobs',
            'delete:jobs'
        ]
    }

    @classmethod
    def get_user_permissions(cls, user_role: str) -> List[str]:
        """ユーザー権限取得"""
        if user_role == 'admin':
            # 管理者は全権限を持つ
            return cls.PERMISSIONS['admin'] + cls.PERMISSIONS['user']
        else:
            return cls.PERMISSIONS.get(user_role, [])

    @classmethod
    def check_permission(cls, user_permissions: List[str], required_permission: str) -> bool:
        """権限チェック"""
        return required_permission in user_permissions

    @classmethod
    def require_permission(cls, permission: str):
        """権限要求デコレータ"""
        def decorator(func):
            async def wrapper(*args, **kwargs):
                # current_userから権限を取得してチェック
                current_user = kwargs.get('current_user')
                if not current_user:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication required"
                    )

                user_permissions = cls.get_user_permissions(current_user.role)
                if not cls.check_permission(user_permissions, permission):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Insufficient permissions"
                    )

                return await func(*args, **kwargs)
            return wrapper
        return decorator

# 認証依存性注入
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """現在のユーザー取得（依存性注入用）"""
    token = credentials.credentials

    try:
        payload = security_manager.verify_token(token)
        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )

        # ここでデータベースからユーザー情報を取得
        # from app.services.user_service import get_user_by_id
        # user = await get_user_by_id(user_id)
        #
        # if user is None:
        #     raise HTTPException(
        #         status_code=status.HTTP_401_UNAUTHORIZED,
        #         detail="User not found"
        #     )

        # 仮のユーザーオブジェクト（実装時にはデータベースから取得）
        class User:
            def __init__(self, user_id: str, email: str, role: str = 'user'):
                self.user_id = user_id
                self.email = email
                self.role = role
                self.permissions = PermissionManager.get_user_permissions(role)

        return User(user_id=user_id, email=payload.get("email", ""), role=payload.get("role", "user"))

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )

# 管理者権限要求
async def get_current_admin_user(current_user=Depends(get_current_user)):
    """管理者ユーザー取得"""
    if current_user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

# セキュリティミドルウェア用のユーティリティ
class SecurityUtils:
    """セキュリティユーティリティ"""

    @staticmethod
    def mask_sensitive_data(data: Dict[str, Any], sensitive_fields: List[str] = None) -> Dict[str, Any]:
        """機密データのマスキング"""
        if sensitive_fields is None:
            sensitive_fields = ['password', 'secret', 'key', 'token']

        masked_data = data.copy()
        for field in sensitive_fields:
            if field in masked_data:
                masked_data[field] = "*" * 8

        return masked_data

    @staticmethod
    def generate_api_key() -> str:
        """APIキー生成"""
        import secrets
        return secrets.token_urlsafe(32)

    @staticmethod
    def validate_password_strength(password: str) -> Dict[str, Any]:
        """パスワード強度検証"""
        errors = []
        score = 0

        if len(password) >= 8:
            score += 1
        else:
            errors.append("パスワードは8文字以上である必要があります")

        if any(c.isupper() for c in password):
            score += 1
        else:
            errors.append("大文字を含める必要があります")

        if any(c.islower() for c in password):
            score += 1
        else:
            errors.append("小文字を含める必要があります")

        if any(c.isdigit() for c in password):
            score += 1
        else:
            errors.append("数字を含める必要があります")

        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if any(c in special_chars for c in password):
            score += 1
        else:
            errors.append("特殊文字を含める必要があります")

        strength_levels = {
            0: "very_weak",
            1: "weak",
            2: "fair",
            3: "good",
            4: "strong",
            5: "very_strong"
        }

        return {
            "strength": strength_levels[score],
            "score": score,
            "max_score": 5,
            "errors": errors,
            "is_valid": len(errors) == 0
        }


# セキュリティ強化機能のクラス群
logger = get_logger(__name__)


class SecurityLevel(Enum):
    """セキュリティレベル"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ThreatType(Enum):
    """脅威の種類"""
    BRUTE_FORCE = "brute_force"
    SQL_INJECTION = "sql_injection"
    XSS = "xss"
    CSRF = "csrf"
    DDoS = "ddos"
    SUSPICIOUS_PATTERN = "suspicious_pattern"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    DATA_EXFILTRATION = "data_exfiltration"


@dataclass
class SecurityEvent:
    """セキュリティイベント"""
    event_id: str
    timestamp: str
    event_type: ThreatType
    severity: SecurityLevel
    source_ip: str
    user_id: Optional[str]
    endpoint: str
    method: str
    user_agent: str
    details: Dict[str, Any]
    action_taken: str
    resolved: bool = False


@dataclass
class AccessRule:
    """アクセス制御ルール"""
    rule_id: str
    name: str
    rule_type: str  # "allow", "deny", "rate_limit"
    conditions: Dict[str, Any]
    action: Dict[str, Any]
    priority: int
    enabled: bool = True
    created_at: str = ""
    expires_at: Optional[str] = None


class IPSecurityManager:
    """IP セキュリティ管理"""

    def __init__(self):
        self.whitelist: Set[str] = set()
        self.blacklist: Set[str] = set()
        self.suspicious_ips: Dict[str, Dict] = {}
        self.geo_restrictions: Dict[str, List[str]] = {}
        self.ip_reputation: Dict[str, float] = {}  # 0.0-1.0 (low-high trust)

    def add_to_whitelist(self, ip_address: str, comment: str = ""):
        """ホワイトリストに追加"""
        try:
            ipaddress.ip_address(ip_address)
            self.whitelist.add(ip_address)
            logger.info("IPホワイトリスト追加",
                       ip_address=ip_address,
                       comment=comment)
        except ValueError as e:
            logger.error("無効なIPアドレス", ip_address=ip_address, error=str(e))

    def add_to_blacklist(self, ip_address: str, reason: str = "", duration_hours: int = 24):
        """ブラックリストに追加"""
        try:
            ipaddress.ip_address(ip_address)
            expires_at = datetime.utcnow() + timedelta(hours=duration_hours)
            self.blacklist.add(ip_address)
            self.suspicious_ips[ip_address] = {
                "reason": reason,
                "added_at": datetime.utcnow().isoformat(),
                "expires_at": expires_at.isoformat(),
                "duration_hours": duration_hours
            }

            log_security_event(
                event_type="ip_blacklisted",
                ip_address=ip_address,
                details={
                    "reason": reason,
                    "duration_hours": duration_hours,
                    "expires_at": expires_at.isoformat()
                }
            )
        except ValueError as e:
            logger.error("無効なIPアドレス", ip_address=ip_address, error=str(e))

    def is_ip_allowed(self, ip_address: str) -> Tuple[bool, str]:
        """IP アドレスが許可されているかチェック"""
        # ホワイトリストチェック
        if ip_address in self.whitelist:
            return True, "whitelisted"

        # ブラックリストチェック
        if ip_address in self.blacklist:
            # 期限切れチェック
            if ip_address in self.suspicious_ips:
                expires_at = datetime.fromisoformat(self.suspicious_ips[ip_address]["expires_at"])
                if datetime.utcnow() > expires_at:
                    self.remove_from_blacklist(ip_address)
                    return True, "blacklist_expired"
            return False, "blacklisted"

        # レピュテーションチェック
        reputation = self.ip_reputation.get(ip_address, 0.5)
        if reputation < 0.3:
            return False, "low_reputation"

        return True, "allowed"

    def remove_from_blacklist(self, ip_address: str):
        """ブラックリストから削除"""
        if ip_address in self.blacklist:
            self.blacklist.remove(ip_address)
        if ip_address in self.suspicious_ips:
            del self.suspicious_ips[ip_address]
        logger.info("IPブラックリスト削除", ip_address=ip_address)

    def update_ip_reputation(self, ip_address: str, score_delta: float):
        """IP レピュテーション更新"""
        current_score = self.ip_reputation.get(ip_address, 0.5)
        new_score = max(0.0, min(1.0, current_score + score_delta))
        self.ip_reputation[ip_address] = new_score

        logger.debug("IPレピュテーション更新",
                    ip_address=ip_address,
                    old_score=current_score,
                    new_score=new_score)

    def analyze_ip_pattern(self, ip_address: str, user_agent: str, endpoint: str) -> Dict[str, Any]:
        """IP パターン分析"""
        analysis = {
            "suspicious": False,
            "reasons": [],
            "risk_score": 0.0
        }

        if self._is_suspicious_user_agent(user_agent):
            analysis["suspicious"] = True
            analysis["reasons"].append("suspicious_user_agent")
            analysis["risk_score"] += 0.3

        if self._is_sensitive_endpoint(endpoint):
            analysis["risk_score"] += 0.2

        return analysis

    def _is_suspicious_user_agent(self, user_agent: str) -> bool:
        """疑わしいユーザーエージェントの検知"""
        suspicious_patterns = [
            r"sqlmap",
            r"nikto",
            r"nessus",
            r"masscan",
            r"python-requests",
            r"curl",
            r"wget",
            r"scanner"
        ]

        for pattern in suspicious_patterns:
            if re.search(pattern, user_agent, re.IGNORECASE):
                return True
        return False

    def _is_sensitive_endpoint(self, endpoint: str) -> bool:
        """センシティブエンドポイントの判定"""
        sensitive_patterns = [
            r"/admin",
            r"/config",
            r"/backup",
            r"/debug",
            r"/api/v1/system",
            r"/metrics"
        ]

        for pattern in sensitive_patterns:
            if re.search(pattern, endpoint):
                return True
        return False


class DynamicRateLimiter:
    """動的レート制限"""

    def __init__(self):
        self.rate_limits: Dict[str, Dict] = {}
        self.request_patterns: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.adaptive_limits: Dict[str, int] = {}

    def set_rate_limit(self, identifier: str, requests_per_minute: int, window_minutes: int = 1):
        """レート制限設定"""
        self.rate_limits[identifier] = {
            "requests_per_minute": requests_per_minute,
            "window_minutes": window_minutes,
            "set_at": time.time()
        }

    def check_rate_limit(self, identifier: str, endpoint: str = "", method: str = "") -> Tuple[bool, Dict]:
        """レート制限チェック"""
        current_time = time.time()

        # パターン記録
        self.request_patterns[identifier].append({
            "timestamp": current_time,
            "endpoint": endpoint,
            "method": method
        })

        # 基本制限チェック
        if identifier in self.rate_limits:
            limit_config = self.rate_limits[identifier]
            window_seconds = limit_config["window_minutes"] * 60
            window_start = current_time - window_seconds

            # ウィンドウ内のリクエスト数カウント
            recent_requests = [
                req for req in self.request_patterns[identifier]
                if req["timestamp"] >= window_start
            ]

            requests_count = len(recent_requests)
            limit = limit_config["requests_per_minute"]

            if requests_count > limit:
                return False, {
                    "exceeded": True,
                    "current_count": requests_count,
                    "limit": limit,
                    "reset_time": window_start + window_seconds
                }

        # 動的分析
        dynamic_analysis = self._analyze_request_pattern(identifier)
        if dynamic_analysis["suspicious"]:
            return False, {
                "exceeded": True,
                "reason": "suspicious_pattern",
                "analysis": dynamic_analysis
            }

        return True, {"exceeded": False}

    def _analyze_request_pattern(self, identifier: str) -> Dict[str, Any]:
        """リクエストパターン分析"""
        patterns = self.request_patterns[identifier]
        if len(patterns) < 10:
            return {"suspicious": False}

        current_time = time.time()
        recent_patterns = [p for p in patterns if current_time - p["timestamp"] <= 300]  # 5分間

        analysis = {
            "suspicious": False,
            "reasons": [],
            "risk_score": 0.0
        }

        # 1. 急激な増加
        if len(recent_patterns) > 100:
            analysis["suspicious"] = True
            analysis["reasons"].append("sudden_spike")
            analysis["risk_score"] += 0.5

        # 2. 一様な間隔
        if len(recent_patterns) >= 20:
            intervals = []
            for i in range(1, len(recent_patterns)):
                intervals.append(recent_patterns[i]["timestamp"] - recent_patterns[i-1]["timestamp"])

            if intervals and max(intervals) - min(intervals) < 0.1:  # 100ms以内の均一間隔
                analysis["suspicious"] = True
                analysis["reasons"].append("uniform_intervals")
                analysis["risk_score"] += 0.4

        # 3. 同一エンドポイントの連続アクセス
        endpoints = [p["endpoint"] for p in recent_patterns[-20:]]
        if len(set(endpoints)) == 1 and len(endpoints) > 15:
            analysis["suspicious"] = True
            analysis["reasons"].append("endpoint_flooding")
            analysis["risk_score"] += 0.3

        return analysis


class IntrusionDetectionSystem:
    """侵入検知システム"""

    def __init__(self):
        self.attack_signatures = self._load_attack_signatures()
        self.anomaly_thresholds = self._load_anomaly_thresholds()
        self.recent_events: deque = deque(maxlen=10000)
        self.threat_levels: Dict[str, float] = defaultdict(float)

    def _load_attack_signatures(self) -> Dict[str, List[str]]:
        """攻撃シグネチャ読み込み"""
        return {
            "sql_injection": [
                r"(\s|'|\")(union|select|insert|update|delete|drop|create|alter|exec)",
                r"(\s|'|\")(or|and)\s+\d+\s*=\s*\d+",
                r"(\s|'|\")(-{2}|\/\*|\*\/)",
                r"(char|varchar|nvarchar)\s*\(\s*\d+\s*\)"
            ],
            "xss": [
                r"<script[^>]*>.*?</script>",
                r"javascript:",
                r"onload\s*=",
                r"onerror\s*=",
                r"<iframe[^>]*>.*?</iframe>"
            ],
            "path_traversal": [
                r"\.\.\/",
                r"\.\.\\",
                r"%2e%2e%2f",
                r"%2e%2e%5c"
            ],
            "command_injection": [
                r"(;|\||&)\s*(cat|ls|ps|whoami|id|pwd)",
                r"(;|\||&)\s*(rm|del|mv|cp)\s+",
                r"\$\(.*\)",
                r"`.*`"
            ]
        }

    def _load_anomaly_thresholds(self) -> Dict[str, float]:
        """異常検知閾値読み込み"""
        return {
            "request_rate_spike": 10.0,  # 通常の10倍
            "error_rate_spike": 0.5,     # エラー率50%以上
            "response_time_spike": 5.0,  # レスポンス時間5倍
            "new_endpoint_ratio": 0.8,   # 新しいエンドポイント80%以上
            "geographic_anomaly": 0.9    # 地理的異常90%以上
        }

    def analyze_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """リクエスト分析"""
        analysis = {
            "threats_detected": [],
            "risk_score": 0.0,
            "recommended_action": "allow"
        }

        # 1. シグネチャベース検知
        signature_results = self._check_signatures(request_data)
        analysis["threats_detected"].extend(signature_results)

        # 2. 異常検知
        anomaly_results = self._check_anomalies(request_data)
        analysis["threats_detected"].extend(anomaly_results)

        # 3. リスクスコア計算
        analysis["risk_score"] = self._calculate_risk_score(analysis["threats_detected"])

        # 4. 推奨アクション決定
        if analysis["risk_score"] >= 0.8:
            analysis["recommended_action"] = "block"
        elif analysis["risk_score"] >= 0.5:
            analysis["recommended_action"] = "challenge"
        elif analysis["risk_score"] >= 0.3:
            analysis["recommended_action"] = "monitor"

        # イベント記録
        event = SecurityEvent(
            event_id=f"ids_{int(time.time() * 1000)}",
            timestamp=datetime.utcnow().isoformat() + "Z",
            event_type=ThreatType.SUSPICIOUS_PATTERN,
            severity=self._get_severity_from_score(analysis["risk_score"]),
            source_ip=request_data.get("source_ip", "unknown"),
            user_id=request_data.get("user_id"),
            endpoint=request_data.get("endpoint", ""),
            method=request_data.get("method", ""),
            user_agent=request_data.get("user_agent", ""),
            details=analysis,
            action_taken=analysis["recommended_action"]
        )

        self.recent_events.append(event)

        return analysis

    def _check_signatures(self, request_data: Dict[str, Any]) -> List[Dict]:
        """シグネチャベース検知"""
        threats = []

        # リクエストの各部分をチェック
        check_fields = ["url", "query_params", "body", "headers", "user_agent"]

        for field in check_fields:
            if field not in request_data:
                continue

            field_value = str(request_data[field])

            for attack_type, signatures in self.attack_signatures.items():
                for signature in signatures:
                    if re.search(signature, field_value, re.IGNORECASE):
                        threats.append({
                            "type": attack_type,
                            "field": field,
                            "signature": signature,
                            "confidence": 0.8
                        })

        return threats

    def _check_anomalies(self, request_data: Dict[str, Any]) -> List[Dict]:
        """異常検知"""
        anomalies = []

        # 実装例：エンドポイント異常
        endpoint = request_data.get("endpoint", "")
        if self._is_unusual_endpoint(endpoint):
            anomalies.append({
                "type": "unusual_endpoint",
                "endpoint": endpoint,
                "confidence": 0.6
            })

        # レスポンス時間異常
        response_time = request_data.get("response_time", 0)
        if response_time > 10.0:  # 10秒以上
            anomalies.append({
                "type": "slow_response",
                "response_time": response_time,
                "confidence": 0.5
            })

        return anomalies

    def _is_unusual_endpoint(self, endpoint: str) -> bool:
        """異常なエンドポイントの判定"""
        unusual_patterns = [
            r"/\.well-known/",
            r"/wp-admin/",
            r"/phpmyadmin/",
            r"/admin/config\.php",
            r"/backup\.(zip|tar|sql)",
            r"/test\.php",
            r"/shell\.php"
        ]

        for pattern in unusual_patterns:
            if re.search(pattern, endpoint, re.IGNORECASE):
                return True
        return False

    def _calculate_risk_score(self, threats: List[Dict]) -> float:
        """リスクスコア計算"""
        if not threats:
            return 0.0

        scores = []
        for threat in threats:
            base_score = threat.get("confidence", 0.5)

            # 脅威タイプによる重み付け
            threat_type = threat.get("type", "")
            if threat_type in ["sql_injection", "command_injection"]:
                base_score *= 1.5
            elif threat_type in ["xss", "path_traversal"]:
                base_score *= 1.2

            scores.append(base_score)

        # 最大スコア + 追加脅威のボーナス
        max_score = max(scores)
        additional_threats = len(scores) - 1
        bonus = min(additional_threats * 0.1, 0.3)

        return min(max_score + bonus, 1.0)

    def _get_severity_from_score(self, score: float) -> SecurityLevel:
        """スコアからセキュリティレベルを決定"""
        if score >= 0.8:
            return SecurityLevel.CRITICAL
        elif score >= 0.6:
            return SecurityLevel.HIGH
        elif score >= 0.4:
            return SecurityLevel.MEDIUM
        else:
            return SecurityLevel.LOW


# グローバルインスタンス（強化機能）
_ip_security_manager: Optional[IPSecurityManager] = None
_dynamic_rate_limiter: Optional[DynamicRateLimiter] = None
_intrusion_detection_system: Optional[IntrusionDetectionSystem] = None


def initialize_security_systems():
    """セキュリティシステム初期化"""
    global _ip_security_manager, _dynamic_rate_limiter, _intrusion_detection_system

    _ip_security_manager = IPSecurityManager()
    _dynamic_rate_limiter = DynamicRateLimiter()
    _intrusion_detection_system = IntrusionDetectionSystem()

    logger.info("セキュリティシステム初期化完了",
               components=["ip_security", "rate_limiter", "ids"])


def get_ip_security_manager() -> IPSecurityManager:
    """IP セキュリティ管理取得"""
    if _ip_security_manager is None:
        initialize_security_systems()
    return _ip_security_manager


def get_dynamic_rate_limiter() -> DynamicRateLimiter:
    """動的レート制限取得"""
    if _dynamic_rate_limiter is None:
        initialize_security_systems()
    return _dynamic_rate_limiter


def get_intrusion_detection_system() -> IntrusionDetectionSystem:
    """侵入検知システム取得"""
    if _intrusion_detection_system is None:
        initialize_security_systems()
    return _intrusion_detection_system


# 便利関数
def check_request_security(request_data: Dict[str, Any]) -> Dict[str, Any]:
    """リクエストセキュリティチェック"""
    ip_manager = get_ip_security_manager()
    rate_limiter = get_dynamic_rate_limiter()
    ids = get_intrusion_detection_system()

    source_ip = request_data.get("source_ip", "")

    result = {
        "allowed": True,
        "reasons": [],
        "actions": [],
        "risk_score": 0.0
    }

    # 1. IP セキュリティチェック
    ip_allowed, ip_reason = ip_manager.is_ip_allowed(source_ip)
    if not ip_allowed:
        result["allowed"] = False
        result["reasons"].append(f"ip_{ip_reason}")
        result["actions"].append("block_ip")

    # 2. レート制限チェック
    rate_allowed, rate_info = rate_limiter.check_rate_limit(
        source_ip,
        request_data.get("endpoint", ""),
        request_data.get("method", "")
    )
    if not rate_allowed:
        result["allowed"] = False
        result["reasons"].append("rate_limit_exceeded")
        result["actions"].append("rate_limit")

    # 3. 侵入検知
    ids_analysis = ids.analyze_request(request_data)
    result["risk_score"] = ids_analysis["risk_score"]

    if ids_analysis["recommended_action"] == "block":
        result["allowed"] = False
        result["reasons"].append("intrusion_detected")
        result["actions"].append("block_threat")
    elif ids_analysis["recommended_action"] == "challenge":
        result["actions"].append("challenge")

    return result