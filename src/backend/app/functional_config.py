"""
関数型実装 - 設定管理
Immutable な設定オブジェクトと Pure Functions による設定管理

関数型設計原則:
- Immutable Configuration: 設定の不変性
- Type Safety: 型安全な設定アクセス
- Validation: 設定値バリデーション
- Environment Separation: 環境別設定
"""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional
from urllib.parse import urlparse


class Environment(Enum):
    """環境種別"""

    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass(frozen=True)
class DatabaseConfig:
    """データベース設定"""

    url: str
    pool_size: int
    max_overflow: int
    pool_timeout: int
    echo: bool

    def __post_init__(self) -> None:
        # URL妥当性チェック
        parsed = urlparse(self.url)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError(f"無効なデータベースURL: {self.url}")

        # プール設定チェック
        if self.pool_size <= 0:
            raise ValueError("pool_size は正の値である必要があります")

        if self.max_overflow < 0:
            raise ValueError("max_overflow は非負の値である必要があります")


@dataclass(frozen=True)
class ScoreConfig:
    """スコア計算設定"""

    basic_weight: float
    seo_weight: float
    personalized_weight: float
    min_threshold: float
    max_threshold: float
    cache_ttl_seconds: int

    def __post_init__(self) -> None:
        # 重み合計チェック
        total_weight = self.basic_weight + self.seo_weight + self.personalized_weight
        if abs(total_weight - 1.0) > 0.001:
            raise ValueError(f"重みの合計は1.0である必要があります: {total_weight}")

        # 閾値チェック
        if not (0.0 <= self.min_threshold <= self.max_threshold <= 100.0):
            raise ValueError("閾値は 0 <= min <= max <= 100 の範囲である必要があります")

        if self.cache_ttl_seconds <= 0:
            raise ValueError("cache_ttl_seconds は正の値である必要があります")


@dataclass(frozen=True)
class BatchConfig:
    """バッチ処理設定"""

    job_import_batch_size: int
    scoring_batch_size: int
    matching_batch_size: int
    max_retry_count: int
    retry_delay_seconds: float
    checkpoint_interval_seconds: int
    memory_cleanup_interval: int

    def __post_init__(self) -> None:
        batch_sizes = [
            self.job_import_batch_size,
            self.scoring_batch_size,
            self.matching_batch_size,
        ]

        for size in batch_sizes:
            if size <= 0:
                raise ValueError("バッチサイズは正の値である必要があります")

        if self.max_retry_count < 0:
            raise ValueError("max_retry_count は非負の値である必要があります")

        if self.retry_delay_seconds < 0:
            raise ValueError("retry_delay_seconds は非負の値である必要があります")


@dataclass(frozen=True)
class EmailConfig:
    """メール設定"""

    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_use_tls: bool
    from_email: str
    from_name: str
    openai_api_key: Optional[str]
    subject_generation_enabled: bool

    def __post_init__(self) -> None:
        if not self.smtp_host:
            raise ValueError("SMTP ホストは必須です")

        if not (1 <= self.smtp_port <= 65535):
            raise ValueError("SMTP ポートは 1-65535 の範囲である必要があります")

        if "@" not in self.from_email:
            raise ValueError("有効な送信者メールアドレスである必要があります")

        if self.subject_generation_enabled and not self.openai_api_key:
            raise ValueError("件名生成有効時は OpenAI API キーが必要です")


@dataclass(frozen=True)
class LoggingConfig:
    """ログ設定"""

    level: str
    format: str
    file_path: Optional[str]
    max_file_size_mb: int
    backup_count: int
    console_output: bool

    def __post_init__(self) -> None:
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if self.level not in valid_levels:
            raise ValueError(f"ログレベルは {valid_levels} のいずれかである必要があります")

        if self.max_file_size_mb <= 0:
            raise ValueError("max_file_size_mb は正の値である必要があります")

        if self.backup_count < 0:
            raise ValueError("backup_count は非負の値である必要があります")


@dataclass(frozen=True)
class ApplicationConfig:
    """アプリケーション全体設定"""

    environment: Environment
    debug: bool
    database: DatabaseConfig
    score: ScoreConfig
    batch: BatchConfig
    email: EmailConfig
    logging: LoggingConfig

    def is_production(self) -> bool:
        """本番環境かチェック"""
        return self.environment == Environment.PRODUCTION

    def is_development(self) -> bool:
        """開発環境かチェック"""
        return self.environment == Environment.DEVELOPMENT

    def should_use_mock_email(self) -> bool:
        """モックメール使用チェック"""
        return not self.is_production()


def get_env_var(key: str, default: Optional[str] = None, required: bool = False) -> str:
    """
    環境変数取得

    Args:
        key: 環境変数キー
        default: デフォルト値
        required: 必須フラグ

    Returns:
        環境変数値

    Raises:
        ValueError: 必須環境変数が未設定
    """
    value = os.getenv(key, default)

    if required and value is None:
        raise ValueError(f"必須環境変数が設定されていません: {key}")

    return value or ""


def get_env_int(key: str, default: int, min_value: Optional[int] = None) -> int:
    """
    整数型環境変数取得

    Args:
        key: 環境変数キー
        default: デフォルト値
        min_value: 最小値

    Returns:
        整数値
    """
    value_str = get_env_var(key, str(default))

    try:
        value = int(value_str)
    except ValueError:
        raise ValueError(f"環境変数 {key} は整数である必要があります: {value_str}")

    if min_value is not None and value < min_value:
        raise ValueError(f"環境変数 {key} は {min_value} 以上である必要があります: {value}")

    return value


def get_env_float(key: str, default: float, min_value: Optional[float] = None) -> float:
    """
    浮動小数点型環境変数取得

    Args:
        key: 環境変数キー
        default: デフォルト値
        min_value: 最小値

    Returns:
        浮動小数点値
    """
    value_str = get_env_var(key, str(default))

    try:
        value = float(value_str)
    except ValueError:
        raise ValueError(f"環境変数 {key} は数値である必要があります: {value_str}")

    if min_value is not None and value < min_value:
        raise ValueError(f"環境変数 {key} は {min_value} 以上である必要があります: {value}")

    return value


def get_env_bool(key: str, default: bool) -> bool:
    """
    真偽値型環境変数取得

    Args:
        key: 環境変数キー
        default: デフォルト値

    Returns:
        真偽値
    """
    value_str = get_env_var(key, str(default))
    return value_str.lower() in ("true", "1", "yes", "on")


def create_database_config() -> DatabaseConfig:
    """データベース設定作成"""
    return DatabaseConfig(
        url=get_env_var(
            "DATABASE_URL",
            "postgresql://localhost:5432/jobmatching",
        ),
        pool_size=get_env_int("DB_POOL_SIZE", 10, min_value=1),
        max_overflow=get_env_int("DB_MAX_OVERFLOW", 20, min_value=0),
        pool_timeout=get_env_int("DB_POOL_TIMEOUT", 30, min_value=1),
        echo=get_env_bool("DB_ECHO", False),
    )


def create_score_config() -> ScoreConfig:
    """スコア設定作成"""
    return ScoreConfig(
        basic_weight=get_env_float("SCORE_BASIC_WEIGHT", 0.30, min_value=0.0),
        seo_weight=get_env_float("SCORE_SEO_WEIGHT", 0.35, min_value=0.0),
        personalized_weight=get_env_float("SCORE_PERSONALIZED_WEIGHT", 0.35, min_value=0.0),
        min_threshold=get_env_float("SCORE_MIN_THRESHOLD", 10.0, min_value=0.0),
        max_threshold=get_env_float("SCORE_MAX_THRESHOLD", 90.0, min_value=0.0),
        cache_ttl_seconds=get_env_int("SCORE_CACHE_TTL", 3600, min_value=1),
    )


def create_batch_config() -> BatchConfig:
    """バッチ設定作成"""
    return BatchConfig(
        job_import_batch_size=get_env_int("BATCH_JOB_IMPORT_SIZE", 1000, min_value=1),
        scoring_batch_size=get_env_int("BATCH_SCORING_SIZE", 5000, min_value=1),
        matching_batch_size=get_env_int("BATCH_MATCHING_SIZE", 50, min_value=1),
        max_retry_count=get_env_int("BATCH_MAX_RETRY", 3, min_value=0),
        retry_delay_seconds=get_env_float("BATCH_RETRY_DELAY", 1.0, min_value=0.0),
        checkpoint_interval_seconds=get_env_int("BATCH_CHECKPOINT_INTERVAL", 300, min_value=1),
        memory_cleanup_interval=get_env_int("BATCH_MEMORY_CLEANUP_INTERVAL", 4, min_value=1),
    )


def create_email_config() -> EmailConfig:
    """メール設定作成"""
    return EmailConfig(
        smtp_host=get_env_var("SMTP_HOST", "localhost"),
        smtp_port=get_env_int("SMTP_PORT", 587, min_value=1),
        smtp_username=get_env_var("SMTP_USERNAME", ""),
        smtp_password=get_env_var("SMTP_PASSWORD", ""),
        smtp_use_tls=get_env_bool("SMTP_USE_TLS", True),
        from_email=get_env_var("SMTP_FROM_EMAIL", "noreply@jobmatching.com"),
        from_name=get_env_var("SMTP_FROM_NAME", "求人マッチング"),
        openai_api_key=get_env_var("OPENAI_API_KEY"),
        subject_generation_enabled=get_env_bool("EMAIL_SUBJECT_GENERATION", True),
    )


def create_logging_config() -> LoggingConfig:
    """ログ設定作成"""
    return LoggingConfig(
        level=get_env_var("LOG_LEVEL", "INFO"),
        format=get_env_var(
            "LOG_FORMAT",
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        ),
        file_path=get_env_var("LOG_FILE_PATH"),
        max_file_size_mb=get_env_int("LOG_MAX_FILE_SIZE_MB", 10, min_value=1),
        backup_count=get_env_int("LOG_BACKUP_COUNT", 3, min_value=0),
        console_output=get_env_bool("LOG_CONSOLE_OUTPUT", True),
    )


def create_application_config() -> ApplicationConfig:
    """
    アプリケーション設定作成

    Returns:
        完全なアプリケーション設定
    """
    env_str = get_env_var("ENVIRONMENT", "development")
    try:
        environment = Environment(env_str)
    except ValueError:
        raise ValueError(f"無効な環境設定: {env_str}")

    return ApplicationConfig(
        environment=environment,
        debug=get_env_bool("DEBUG", environment != Environment.PRODUCTION),
        database=create_database_config(),
        score=create_score_config(),
        batch=create_batch_config(),
        email=create_email_config(),
        logging=create_logging_config(),
    )


# 設定検証関数
def validate_config(config: ApplicationConfig) -> List[str]:
    """
    設定妥当性検証

    Args:
        config: アプリケーション設定

    Returns:
        エラーメッセージリスト
    """
    errors = []

    # 本番環境固有チェック
    if config.is_production():
        if config.debug:
            errors.append("本番環境でデバッグモードが有効です")

        if config.database.echo:
            errors.append("本番環境でデータベースエコーが有効です")

        if not config.email.openai_api_key and config.email.subject_generation_enabled:
            errors.append("本番環境で件名生成が有効ですが API キーが未設定です")

    # 開発環境固有チェック
    if config.is_development():
        if config.batch.scoring_batch_size > 1000:
            errors.append("開発環境でスコア計算バッチサイズが大きすぎます")

    return errors


# 環境別デフォルト設定
def get_development_config() -> ApplicationConfig:
    """開発環境設定取得"""
    os.environ.setdefault("ENVIRONMENT", "development")
    os.environ.setdefault("DEBUG", "true")
    os.environ.setdefault("DB_ECHO", "true")
    os.environ.setdefault("BATCH_SCORING_SIZE", "100")
    os.environ.setdefault("LOG_LEVEL", "DEBUG")

    return create_application_config()


def get_testing_config() -> ApplicationConfig:
    """テスト環境設定取得"""
    os.environ.setdefault("ENVIRONMENT", "testing")
    os.environ.setdefault("DEBUG", "true")
    os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
    os.environ.setdefault("BATCH_SCORING_SIZE", "10")
    os.environ.setdefault("EMAIL_SUBJECT_GENERATION", "false")
    os.environ.setdefault("LOG_LEVEL", "WARNING")

    return create_application_config()


def get_production_config() -> ApplicationConfig:
    """本番環境設定取得"""
    os.environ.setdefault("ENVIRONMENT", "production")
    os.environ.setdefault("DEBUG", "false")
    os.environ.setdefault("DB_ECHO", "false")
    os.environ.setdefault("LOG_LEVEL", "INFO")

    config = create_application_config()

    # 本番環境設定検証
    errors = validate_config(config)
    if errors:
        raise ValueError(f"本番環境設定エラー: {', '.join(errors)}")

    return config


# 設定ファクトリー
CONFIG_FACTORIES = {
    Environment.DEVELOPMENT: get_development_config,
    Environment.TESTING: get_testing_config,
    Environment.PRODUCTION: get_production_config,
}


def get_config(environment: Optional[Environment] = None) -> ApplicationConfig:
    """
    環境別設定取得

    Args:
        environment: 環境種別（None の場合は環境変数から取得）

    Returns:
        アプリケーション設定
    """
    if environment is None:
        env_str = get_env_var("ENVIRONMENT", "development")
        environment = Environment(env_str)

    factory = CONFIG_FACTORIES.get(environment)
    if factory is None:
        raise ValueError(f"未対応の環境: {environment}")

    return factory()