"""
リアルタイム監視機能
システムメトリクス、アプリケーションメトリクス、パフォーマンス監視

実装機能:
- Prometheusメトリクス対応
- システムリソース監視
- アプリケーションメトリクス
- カスタムメトリクス
- ヘルスチェック強化
"""

import time
import psutil
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from prometheus_client import Counter, Histogram, Gauge, Info, generate_latest, CollectorRegistry, REGISTRY
import threading
import json

from app.core.logging import get_logger, log_performance, log_error_with_context

logger = get_logger(__name__)


@dataclass
class SystemMetrics:
    """システムメトリクス"""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_usage_percent: float
    disk_used_gb: float
    disk_total_gb: float
    load_average: List[float]
    network_io_sent_mb: float
    network_io_recv_mb: float
    process_count: int
    thread_count: int


@dataclass
class ApplicationMetrics:
    """アプリケーションメトリクス"""
    timestamp: str
    active_connections: int
    request_count_total: int
    request_rate_per_minute: float
    average_response_time_ms: float
    error_count_total: int
    error_rate_percent: float
    active_users: int
    job_processing_count: int
    email_queue_size: int
    batch_processing_status: str


class PrometheusMetrics:
    """Prometheusメトリクス定義"""

    def __init__(self, registry=None):
        if registry is None:
            registry = REGISTRY

        # 既存のメトリクスをクリア
        collectors_to_remove = []
        for collector in list(registry._collector_to_names.keys()):
            try:
                registry.unregister(collector)
            except KeyError:
                pass

        # システムメトリクス
        self.cpu_usage = Gauge('system_cpu_usage_percent', 'CPU使用率', registry=registry)
        self.memory_usage = Gauge('system_memory_usage_percent', 'メモリ使用率', registry=registry)
        self.memory_used = Gauge('system_memory_used_bytes', 'メモリ使用量', registry=registry)
        self.disk_usage = Gauge('system_disk_usage_percent', 'ディスク使用率', registry=registry)
        self.load_average = Gauge('system_load_average', 'システム負荷', ['interval'], registry=registry)
        self.network_io = Gauge('system_network_io_bytes', 'ネットワークI/O', ['direction'], registry=registry)

        # アプリケーションメトリクス
        self.http_requests_total = Counter('http_requests_total', 'HTTPリクエスト総数', ['method', 'endpoint', 'status'], registry=registry)
        self.http_request_duration = Histogram('http_request_duration_seconds', 'HTTPリクエスト処理時間', ['method', 'endpoint'], registry=registry)
        self.active_connections = Gauge('app_active_connections', 'アクティブ接続数', registry=registry)
        self.active_users = Gauge('app_active_users', 'アクティブユーザー数', registry=registry)
        self.job_processing_count = Gauge('app_job_processing_count', '処理中求人数', registry=registry)
        self.email_queue_size = Gauge('app_email_queue_size', 'メール送信キューサイズ', registry=registry)
        self.error_count = Counter('app_error_count', 'エラー発生数', ['error_type'], registry=registry)

        # ビジネスメトリクス
        self.jobs_matched_total = Counter('business_jobs_matched_total', 'マッチング成功数', registry=registry)
        self.emails_sent_total = Counter('business_emails_sent_total', 'メール送信数', ['type'], registry=registry)
        self.user_registrations_total = Counter('business_user_registrations_total', 'ユーザー登録数', registry=registry)

        # カスタムメトリクス
        self.batch_processing_duration = Histogram('batch_processing_duration_seconds', 'バッチ処理時間', ['batch_type'], registry=registry)
        self.database_query_duration = Histogram('database_query_duration_seconds', 'データベースクエリ時間', ['query_type'], registry=registry)


class SystemMonitor:
    """システムリソース監視"""

    def __init__(self, collection_interval: int = 30):
        self.collection_interval = collection_interval
        self.prometheus_metrics = PrometheusMetrics()
        self.is_running = False
        self.monitor_thread = None
        self._network_stats_prev = None

    def start_monitoring(self):
        """監視開始"""
        if not self.is_running:
            self.is_running = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
            logger.info("システム監視開始", interval=self.collection_interval)

    def stop_monitoring(self):
        """監視停止"""
        self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        logger.info("システム監視停止")

    def _monitor_loop(self):
        """監視ループ"""
        while self.is_running:
            try:
                metrics = self.collect_system_metrics()
                self._update_prometheus_system_metrics(metrics)

                logger.debug("システムメトリクス収集完了",
                           cpu=metrics.cpu_percent,
                           memory=metrics.memory_percent,
                           disk=metrics.disk_usage_percent)

            except Exception as e:
                log_error_with_context(e, {"component": "system_monitor"})

            time.sleep(self.collection_interval)

    def collect_system_metrics(self) -> SystemMetrics:
        """システムメトリクス収集"""
        # CPU情報
        cpu_percent = psutil.cpu_percent(interval=1)

        # メモリ情報
        memory = psutil.virtual_memory()
        memory_used_gb = memory.used / (1024**3)
        memory_total_gb = memory.total / (1024**3)

        # ディスク情報
        disk = psutil.disk_usage('/')
        disk_used_gb = disk.used / (1024**3)
        disk_total_gb = disk.total / (1024**3)

        # システム負荷
        load_average = list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0.0, 0.0, 0.0]

        # ネットワークI/O
        network_stats = psutil.net_io_counters()
        network_sent_mb = network_stats.bytes_sent / (1024**2)
        network_recv_mb = network_stats.bytes_recv / (1024**2)

        # プロセス情報
        process_count = len(psutil.pids())
        thread_count = sum(p.num_threads() for p in psutil.process_iter(['num_threads']) if p.info['num_threads'])

        return SystemMetrics(
            timestamp=datetime.utcnow().isoformat() + "Z",
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_used_gb=memory_used_gb,
            memory_total_gb=memory_total_gb,
            disk_usage_percent=disk.percent,
            disk_used_gb=disk_used_gb,
            disk_total_gb=disk_total_gb,
            load_average=load_average,
            network_io_sent_mb=network_sent_mb,
            network_io_recv_mb=network_recv_mb,
            process_count=process_count,
            thread_count=thread_count
        )

    def _update_prometheus_system_metrics(self, metrics: SystemMetrics):
        """Prometheusシステムメトリクス更新"""
        self.prometheus_metrics.cpu_usage.set(metrics.cpu_percent)
        self.prometheus_metrics.memory_usage.set(metrics.memory_percent)
        self.prometheus_metrics.memory_used.set(metrics.memory_used_gb * 1024**3)
        self.prometheus_metrics.disk_usage.set(metrics.disk_usage_percent)

        # システム負荷
        for i, load in enumerate(metrics.load_average):
            interval = ['1m', '5m', '15m'][i]
            self.prometheus_metrics.load_average.labels(interval=interval).set(load)

        # ネットワークI/O
        self.prometheus_metrics.network_io.labels(direction='sent').set(metrics.network_io_sent_mb * 1024**2)
        self.prometheus_metrics.network_io.labels(direction='recv').set(metrics.network_io_recv_mb * 1024**2)


class ApplicationMonitor:
    """アプリケーション監視"""

    def __init__(self):
        self.prometheus_metrics = PrometheusMetrics()
        self.request_history = deque(maxlen=1000)
        self.response_times = deque(maxlen=100)
        self.error_counts = defaultdict(int)
        self.active_connections_count = 0
        self.active_users_count = 0
        self.job_processing_count = 0
        self.email_queue_size = 0

    def record_request(self, method: str, endpoint: str, status_code: int, duration: float):
        """HTTPリクエスト記録"""
        timestamp = time.time()

        # Prometheusメトリクス更新
        self.prometheus_metrics.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status=str(status_code)
        ).inc()

        self.prometheus_metrics.http_request_duration.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)

        # 内部統計更新
        self.request_history.append({
            'timestamp': timestamp,
            'method': method,
            'endpoint': endpoint,
            'status_code': status_code,
            'duration': duration
        })

        self.response_times.append(duration)

        # エラー記録
        if status_code >= 400:
            self.error_counts[f"{status_code}"] += 1
            self.prometheus_metrics.error_count.labels(error_type=f"http_{status_code}").inc()

        logger.debug("HTTPリクエスト記録",
                    method=method,
                    endpoint=endpoint,
                    status_code=status_code,
                    duration_ms=duration * 1000)

    def record_business_event(self, event_type: str, count: int = 1, metadata: Dict = None):
        """ビジネスイベント記録"""
        if event_type == "job_matched":
            self.prometheus_metrics.jobs_matched_total.inc(count)
        elif event_type == "email_sent":
            email_type = metadata.get('type', 'unknown') if metadata else 'unknown'
            self.prometheus_metrics.emails_sent_total.labels(type=email_type).inc(count)
        elif event_type == "user_registered":
            self.prometheus_metrics.user_registrations_total.inc(count)

        logger.info("ビジネスイベント記録",
                   event_type=event_type,
                   count=count,
                   metadata=metadata or {})

    def update_application_status(self, **kwargs):
        """アプリケーション状態更新"""
        for key, value in kwargs.items():
            if key == "active_connections":
                self.active_connections_count = value
                self.prometheus_metrics.active_connections.set(value)
            elif key == "active_users":
                self.active_users_count = value
                self.prometheus_metrics.active_users.set(value)
            elif key == "job_processing_count":
                self.job_processing_count = value
                self.prometheus_metrics.job_processing_count.set(value)
            elif key == "email_queue_size":
                self.email_queue_size = value
                self.prometheus_metrics.email_queue_size.set(value)

    def collect_application_metrics(self) -> ApplicationMetrics:
        """アプリケーションメトリクス収集"""
        current_time = time.time()

        # 過去1分間のリクエスト数計算
        recent_requests = [
            req for req in self.request_history
            if current_time - req['timestamp'] <= 60
        ]
        request_rate = len(recent_requests)

        # 平均レスポンス時間計算
        avg_response_time = (
            sum(self.response_times) / len(self.response_times) * 1000
            if self.response_times else 0
        )

        # エラー率計算
        total_requests = len(self.request_history)
        total_errors = sum(self.error_counts.values())
        error_rate = (total_errors / total_requests * 100) if total_requests > 0 else 0

        return ApplicationMetrics(
            timestamp=datetime.utcnow().isoformat() + "Z",
            active_connections=self.active_connections_count,
            request_count_total=total_requests,
            request_rate_per_minute=request_rate,
            average_response_time_ms=avg_response_time,
            error_count_total=total_errors,
            error_rate_percent=error_rate,
            active_users=self.active_users_count,
            job_processing_count=self.job_processing_count,
            email_queue_size=self.email_queue_size,
            batch_processing_status="running"  # TODO: 実際のバッチ状態から取得
        )


class PerformanceProfiler:
    """パフォーマンスプロファイラー"""

    def __init__(self):
        self.prometheus_metrics = PrometheusMetrics()
        self.active_operations = {}

    def start_operation(self, operation_id: str, operation_type: str) -> str:
        """操作開始"""
        start_time = time.time()
        self.active_operations[operation_id] = {
            'type': operation_type,
            'start_time': start_time
        }
        return operation_id

    def end_operation(self, operation_id: str, metadata: Dict = None):
        """操作終了"""
        if operation_id not in self.active_operations:
            logger.warning("未知の操作ID", operation_id=operation_id)
            return

        operation = self.active_operations.pop(operation_id)
        duration = time.time() - operation['start_time']
        operation_type = operation['type']

        # Prometheusメトリクス更新
        if operation_type.startswith('batch_'):
            self.prometheus_metrics.batch_processing_duration.labels(
                batch_type=operation_type
            ).observe(duration)
        elif operation_type.startswith('db_'):
            self.prometheus_metrics.database_query_duration.labels(
                query_type=operation_type
            ).observe(duration)

        # パフォーマンスログ記録
        log_performance(operation_type, duration, metadata or {})

        logger.info("操作完了",
                   operation_id=operation_id,
                   operation_type=operation_type,
                   duration_seconds=duration,
                   metadata=metadata or {})

    def profile_function(self, func_name: str, operation_type: str = "function"):
        """関数プロファイリングデコレータ"""
        def decorator(func):
            def wrapper(*args, **kwargs):
                operation_id = f"{func_name}_{int(time.time() * 1000)}"
                self.start_operation(operation_id, operation_type)

                try:
                    result = func(*args, **kwargs)
                    self.end_operation(operation_id, {"status": "success"})
                    return result
                except Exception as e:
                    self.end_operation(operation_id, {"status": "error", "error": str(e)})
                    raise
            return wrapper
        return decorator


class HealthChecker:
    """ヘルスチェック機能"""

    def __init__(self):
        self.health_checks = {}
        self.last_check_time = {}
        self.check_results = {}

    def register_health_check(self, name: str, check_func, interval: int = 60, timeout: int = 30):
        """ヘルスチェック登録"""
        self.health_checks[name] = {
            'func': check_func,
            'interval': interval,
            'timeout': timeout
        }
        self.last_check_time[name] = 0
        self.check_results[name] = None

        logger.info("ヘルスチェック登録", name=name, interval=interval)

    async def run_health_checks(self) -> Dict[str, Any]:
        """全ヘルスチェック実行"""
        current_time = time.time()
        results = {}

        for name, config in self.health_checks.items():
            # インターバルチェック
            if current_time - self.last_check_time[name] < config['interval']:
                results[name] = self.check_results[name]
                continue

            # ヘルスチェック実行
            try:
                check_func = config['func']
                if asyncio.iscoroutinefunction(check_func):
                    result = await asyncio.wait_for(check_func(), timeout=config['timeout'])
                else:
                    result = check_func()

                self.check_results[name] = {
                    'status': 'healthy',
                    'timestamp': datetime.utcnow().isoformat() + "Z",
                    'details': result if isinstance(result, dict) else {'result': result}
                }

            except Exception as e:
                self.check_results[name] = {
                    'status': 'unhealthy',
                    'timestamp': datetime.utcnow().isoformat() + "Z",
                    'error': str(e)
                }
                logger.error("ヘルスチェック失敗", name=name, error=str(e))

            self.last_check_time[name] = current_time
            results[name] = self.check_results[name]

        return results

    def get_overall_health(self) -> Dict[str, Any]:
        """全体ヘルス状態取得"""
        healthy_count = sum(
            1 for result in self.check_results.values()
            if result and result.get('status') == 'healthy'
        )
        total_count = len(self.check_results)

        overall_status = 'healthy' if healthy_count == total_count else 'degraded'
        if healthy_count == 0:
            overall_status = 'unhealthy'

        return {
            'status': overall_status,
            'healthy_checks': healthy_count,
            'total_checks': total_count,
            'timestamp': datetime.utcnow().isoformat() + "Z",
            'checks': self.check_results
        }


# グローバルインスタンス
_system_monitor: Optional[SystemMonitor] = None
_application_monitor: Optional[ApplicationMonitor] = None
_performance_profiler: Optional[PerformanceProfiler] = None
_health_checker: Optional[HealthChecker] = None


def initialize_monitoring(system_interval: int = 30):
    """監視システム初期化"""
    global _system_monitor, _application_monitor, _performance_profiler, _health_checker

    _system_monitor = SystemMonitor(system_interval)
    _application_monitor = ApplicationMonitor()
    _performance_profiler = PerformanceProfiler()
    _health_checker = HealthChecker()

    # システム監視開始
    _system_monitor.start_monitoring()

    logger.info("監視システム初期化完了",
               system_interval=system_interval,
               components=["system", "application", "performance", "health"])


def get_system_monitor() -> SystemMonitor:
    """システム監視取得"""
    if _system_monitor is None:
        initialize_monitoring()
    return _system_monitor


def get_application_monitor() -> ApplicationMonitor:
    """アプリケーション監視取得"""
    if _application_monitor is None:
        initialize_monitoring()
    return _application_monitor


def get_performance_profiler() -> PerformanceProfiler:
    """パフォーマンスプロファイラー取得"""
    if _performance_profiler is None:
        initialize_monitoring()
    return _performance_profiler


def get_health_checker() -> HealthChecker:
    """ヘルスチェッカー取得"""
    if _health_checker is None:
        initialize_monitoring()
    return _health_checker


def get_prometheus_metrics() -> str:
    """Prometheusメトリクス出力"""
    return generate_latest()


async def get_comprehensive_status() -> Dict[str, Any]:
    """包括的ステータス取得"""
    system_metrics = get_system_monitor().collect_system_metrics()
    app_metrics = get_application_monitor().collect_application_metrics()
    health_status = await get_health_checker().run_health_checks()

    return {
        'timestamp': datetime.utcnow().isoformat() + "Z",
        'system': asdict(system_metrics),
        'application': asdict(app_metrics),
        'health': get_health_checker().get_overall_health(),
        'version': '1.0.0'
    }


def shutdown_monitoring():
    """監視システム終了"""
    global _system_monitor
    if _system_monitor:
        _system_monitor.stop_monitoring()

    logger.info("監視システム終了")


# 便利関数とデコレータ
def monitor_performance(operation_type: str = "function"):
    """パフォーマンス監視デコレータ"""
    def decorator(func):
        return get_performance_profiler().profile_function(func.__name__, operation_type)(func)
    return decorator


def record_request_metrics(method: str, endpoint: str, status_code: int, duration: float):
    """リクエストメトリクス記録"""
    get_application_monitor().record_request(method, endpoint, status_code, duration)


def record_business_metrics(event_type: str, count: int = 1, metadata: Dict = None):
    """ビジネスメトリクス記録"""
    get_application_monitor().record_business_event(event_type, count, metadata)


def update_app_status(**kwargs):
    """アプリケーション状態更新"""
    get_application_monitor().update_application_status(**kwargs)