"""
構造化ログシステム
structlog導入とJSON形式ログ出力、分散トレーシング対応

実装機能:
- structlog導入
- JSON形式ログ出力
- 分散トレーシング対応
- ログレベル動的変更
"""

import json
import logging
import logging.config
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union
import structlog
from structlog.types import EventDict
import traceback


# コンテキスト変数（分散トレーシング用）
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
user_id_var: ContextVar[Optional[str]] = ContextVar('user_id', default=None)
batch_id_var: ContextVar[Optional[str]] = ContextVar('batch_id', default=None)


class CustomJSONFormatter(logging.Formatter):
    """カスタムJSON フォーマッター"""

    def format(self, record: logging.LogRecord) -> str:
        # 基本ログ情報
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "thread": record.thread,
            "thread_name": record.threadName,
            "process": record.process,
        }

        # コンテキスト情報を追加
        request_id = request_id_var.get()
        if request_id:
            log_entry["request_id"] = request_id

        user_id = user_id_var.get()
        if user_id:
            log_entry["user_id"] = user_id

        batch_id = batch_id_var.get()
        if batch_id:
            log_entry["batch_id"] = batch_id

        # 例外情報
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info)
            }

        # 追加属性
        extra_fields = {}
        for key, value in record.__dict__.items():
            if key not in {
                'name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                'filename', 'module', 'exc_info', 'exc_text', 'stack_info',
                'lineno', 'funcName', 'created', 'msecs', 'relativeCreated',
                'thread', 'threadName', 'processName', 'process', 'getMessage'
            }:
                extra_fields[key] = value

        if extra_fields:
            log_entry["extra"] = extra_fields

        return json.dumps(log_entry, ensure_ascii=False, default=str)


class StructuredLogger:
    """構造化ログ管理クラス"""

    def __init__(self, app_name: str = "job_matching_system", log_level: str = "INFO"):
        self.app_name = app_name
        self.log_level = log_level.upper()
        self.logger = None
        self._setup_logging()

    def _setup_logging(self):
        """ログシステム設定"""
        # structlog設定
        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                structlog.processors.StackInfoRenderer(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.dev.ConsoleRenderer() if sys.stderr.isatty() else structlog.processors.JSONRenderer(),
            ],
            wrapper_class=structlog.make_filtering_bound_logger(
                getattr(logging, self.log_level)
            ),
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )

        # 標準logging設定
        logging_config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": CustomJSONFormatter,
                },
                "standard": {
                    "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "level": self.log_level,
                    "formatter": "json" if not sys.stderr.isatty() else "standard",
                    "stream": "ext://sys.stderr"
                },
                "file": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": self.log_level,
                    "formatter": "json",
                    "filename": "logs/application.log",
                    "maxBytes": 10485760,  # 10MB
                    "backupCount": 5,
                    "encoding": "utf-8"
                },
                "error_file": {
                    "class": "logging.handlers.RotatingFileHandler",
                    "level": "ERROR",
                    "formatter": "json",
                    "filename": "logs/error.log",
                    "maxBytes": 10485760,  # 10MB
                    "backupCount": 10,
                    "encoding": "utf-8"
                }
            },
            "loggers": {
                "": {  # ルートロガー
                    "handlers": ["console", "file", "error_file"],
                    "level": self.log_level,
                    "propagate": False
                },
                "uvicorn": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False
                },
                "sqlalchemy": {
                    "handlers": ["file"],
                    "level": "WARNING",
                    "propagate": False
                },
                "aiohttp": {
                    "handlers": ["file"],
                    "level": "WARNING",
                    "propagate": False
                }
            }
        }

        # ログディレクトリ作成
        Path("logs").mkdir(exist_ok=True)

        # ログ設定適用
        logging.config.dictConfig(logging_config)

        self.logger = structlog.get_logger(self.app_name)

    def get_logger(self, name: str = None) -> structlog.BoundLogger:
        """構造化ロガー取得"""
        if name:
            return structlog.get_logger(name)
        return self.logger

    def set_log_level(self, level: str):
        """ログレベル動的変更"""
        level = level.upper()
        if level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            self.log_level = level

            # 全ハンドラーのレベルを更新
            root_logger = logging.getLogger()
            root_logger.setLevel(getattr(logging, level))

            for handler in root_logger.handlers:
                if handler.name != "error_file":  # エラーログは常にERROR以上
                    handler.setLevel(getattr(logging, level))

            self.logger.info("ログレベル変更", old_level=self.log_level, new_level=level)

    def create_request_context(self, request_id: str = None, user_id: str = None) -> str:
        """リクエストコンテキスト作成"""
        if request_id is None:
            request_id = str(uuid.uuid4())

        request_id_var.set(request_id)
        if user_id:
            user_id_var.set(user_id)

        return request_id

    def create_batch_context(self, batch_id: str) -> str:
        """バッチ処理コンテキスト作成"""
        batch_id_var.set(batch_id)
        return batch_id

    def clear_context(self):
        """コンテキストクリア"""
        request_id_var.set(None)
        user_id_var.set(None)
        batch_id_var.set(None)


class LogMetrics:
    """ログメトリクス収集"""

    def __init__(self):
        self.metrics = {
            "debug_count": 0,
            "info_count": 0,
            "warning_count": 0,
            "error_count": 0,
            "critical_count": 0,
            "total_logs": 0,
            "start_time": time.time()
        }

    def increment(self, level: str):
        """レベル別カウント増加"""
        level_key = f"{level.lower()}_count"
        if level_key in self.metrics:
            self.metrics[level_key] += 1
        self.metrics["total_logs"] += 1

    def get_metrics(self) -> Dict[str, Any]:
        """メトリクス取得"""
        current_time = time.time()
        uptime = current_time - self.metrics["start_time"]

        return {
            **self.metrics,
            "uptime_seconds": uptime,
            "logs_per_minute": self.metrics["total_logs"] / (uptime / 60) if uptime > 0 else 0,
            "error_rate": (
                (self.metrics["error_count"] + self.metrics["critical_count"])
                / self.metrics["total_logs"]
                if self.metrics["total_logs"] > 0 else 0
            )
        }


class MetricsHandler(logging.Handler):
    """メトリクス収集ハンドラー"""

    def __init__(self, metrics: LogMetrics):
        super().__init__()
        self.metrics = metrics

    def emit(self, record: logging.LogRecord):
        self.metrics.increment(record.levelname)


# グローバルインスタンス
_global_structured_logger: Optional[StructuredLogger] = None
_global_log_metrics: Optional[LogMetrics] = None


def configure_logging(app_name: str = "job_matching_system", log_level: str = "INFO") -> StructuredLogger:
    """ログシステム設定"""
    global _global_structured_logger, _global_log_metrics

    _global_structured_logger = StructuredLogger(app_name, log_level)
    _global_log_metrics = LogMetrics()

    # メトリクス収集ハンドラーを追加
    metrics_handler = MetricsHandler(_global_log_metrics)
    logging.getLogger().addHandler(metrics_handler)

    return _global_structured_logger


def get_logger(name: str = None) -> structlog.BoundLogger:
    """構造化ロガー取得"""
    if _global_structured_logger is None:
        configure_logging()

    return _global_structured_logger.get_logger(name)


def set_log_level(level: str):
    """ログレベル動的変更"""
    if _global_structured_logger:
        _global_structured_logger.set_log_level(level)


def create_request_context(request_id: str = None, user_id: str = None) -> str:
    """リクエストコンテキスト作成"""
    if _global_structured_logger is None:
        configure_logging()

    return _global_structured_logger.create_request_context(request_id, user_id)


def create_batch_context(batch_id: str) -> str:
    """バッチ処理コンテキスト作成"""
    if _global_structured_logger is None:
        configure_logging()

    return _global_structured_logger.create_batch_context(batch_id)


def clear_context():
    """コンテキストクリア"""
    if _global_structured_logger:
        _global_structured_logger.clear_context()


def get_log_metrics() -> Dict[str, Any]:
    """ログメトリクス取得"""
    if _global_log_metrics:
        return _global_log_metrics.get_metrics()
    return {}


# 便利関数
def log_function_call(func_name: str, args: Dict = None, kwargs: Dict = None):
    """関数呼び出しログ"""
    logger = get_logger("function_trace")
    logger.info("関数呼び出し", function=func_name, args=args, kwargs=kwargs)


def log_performance(operation: str, duration: float, metadata: Dict = None):
    """パフォーマンスログ"""
    logger = get_logger("performance")
    logger.info("パフォーマンス測定",
                operation=operation,
                duration_seconds=duration,
                metadata=metadata or {})


def log_security_event(event_type: str, user_id: str = None, ip_address: str = None, details: Dict = None):
    """セキュリティイベントログ"""
    logger = get_logger("security")
    logger.warning("セキュリティイベント",
                   event_type=event_type,
                   user_id=user_id,
                   ip_address=ip_address,
                   details=details or {})


def log_business_event(event_type: str, entity_id: str = None, metadata: Dict = None):
    """ビジネスイベントログ"""
    logger = get_logger("business")
    logger.info("ビジネスイベント",
                event_type=event_type,
                entity_id=entity_id,
                metadata=metadata or {})


def log_error_with_context(error: Exception, context: Dict = None):
    """コンテキスト付きエラーログ"""
    logger = get_logger("error")
    logger.error("エラー発生",
                 error_type=type(error).__name__,
                 error_message=str(error),
                 context=context or {},
                 exc_info=True)


# デコレータ
def log_execution_time(logger_name: str = "performance"):
    """実行時間ログデコレータ"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                log_performance(func.__name__, execution_time, {"status": "success"})
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                log_performance(func.__name__, execution_time, {"status": "error", "error": str(e)})
                raise
        return wrapper
    return decorator


def log_api_call(logger_name: str = "api"):
    """API呼び出しログデコレータ"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            logger = get_logger(logger_name)
            logger.info("API呼び出し開始", function=func.__name__)

            try:
                result = func(*args, **kwargs)
                logger.info("API呼び出し成功", function=func.__name__)
                return result
            except Exception as e:
                logger.error("API呼び出し失敗", function=func.__name__, error=str(e))
                raise
        return wrapper
    return decorator