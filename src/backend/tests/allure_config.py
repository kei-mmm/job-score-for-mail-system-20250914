"""
Allure テストレポート設定
T016: Allureレポートの実装
"""

import json
import os
import allure
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class TestEnvironmentInfo:
    """テスト環境情報"""
    python_version: str
    fastapi_version: str
    database_url: str
    test_environment: str
    execution_date: str
    commit_hash: Optional[str] = None
    branch: Optional[str] = None
    build_number: Optional[str] = None


class AllureReportConfig:
    """Allureレポート設定クラス"""

    def __init__(self, results_dir: str = "allure-results"):
        self.results_dir = results_dir
        self.environment_info = self._gather_environment_info()

    def _gather_environment_info(self) -> TestEnvironmentInfo:
        """環境情報の収集"""
        import sys
        import subprocess

        # Git情報の取得
        commit_hash = None
        branch = None
        try:
            commit_hash = subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                stderr=subprocess.DEVNULL
            ).decode().strip()

            branch = subprocess.check_output(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                stderr=subprocess.DEVNULL
            ).decode().strip()
        except:
            pass

        return TestEnvironmentInfo(
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            fastapi_version=self._get_package_version("fastapi"),
            database_url=os.getenv("DATABASE_URL", "postgresql://localhost/test"),
            test_environment=os.getenv("TEST_ENVIRONMENT", "local"),
            execution_date=datetime.now().isoformat(),
            commit_hash=commit_hash,
            branch=branch,
            build_number=os.getenv("GITHUB_RUN_NUMBER")
        )

    def _get_package_version(self, package_name: str) -> str:
        """パッケージバージョンの取得"""
        try:
            import importlib.metadata
            return importlib.metadata.version(package_name)
        except:
            return "unknown"

    def setup_allure_environment(self):
        """Allure環境ファイルの作成"""
        os.makedirs(self.results_dir, exist_ok=True)

        # environment.properties ファイル作成
        env_properties = [
            f"Python.Version={self.environment_info.python_version}",
            f"FastAPI.Version={self.environment_info.fastapi_version}",
            f"Database.URL={self.environment_info.database_url}",
            f"Test.Environment={self.environment_info.test_environment}",
            f"Execution.Date={self.environment_info.execution_date}",
        ]

        if self.environment_info.commit_hash:
            env_properties.append(f"Git.Commit={self.environment_info.commit_hash}")

        if self.environment_info.branch:
            env_properties.append(f"Git.Branch={self.environment_info.branch}")

        if self.environment_info.build_number:
            env_properties.append(f"Build.Number={self.environment_info.build_number}")

        with open(f"{self.results_dir}/environment.properties", "w") as f:
            f.write("\n".join(env_properties))

        # executor.json ファイル作成
        executor_info = {
            "name": "pytest",
            "type": "pytest",
            "buildName": f"Build #{self.environment_info.build_number or 'local'}",
            "buildUrl": f"https://github.com/repo/actions/runs/{os.getenv('GITHUB_RUN_ID', '')}",
            "reportName": "Job Matching System Test Report",
            "reportUrl": ""
        }

        with open(f"{self.results_dir}/executor.json", "w") as f:
            json.dump(executor_info, f, indent=2)

        print(f"✅ Allure environment configured: {self.results_dir}")

    def add_test_categories(self):
        """テストカテゴリの定義"""
        categories = [
            {
                "name": "Critical bugs",
                "description": "Critical severity bugs",
                "matchedStatuses": ["failed"],
                "messageRegex": ".*critical.*"
            },
            {
                "name": "Security issues",
                "description": "Security related test failures",
                "matchedStatuses": ["failed"],
                "messageRegex": ".*security.*|.*vulnerability.*"
            },
            {
                "name": "Performance issues",
                "description": "Performance test failures",
                "matchedStatuses": ["failed"],
                "messageRegex": ".*performance.*|.*benchmark.*|.*timeout.*"
            },
            {
                "name": "Flaky tests",
                "description": "Tests that fail occasionally",
                "matchedStatuses": ["failed", "broken"],
                "messageRegex": ".*flaky.*|.*intermittent.*"
            },
            {
                "name": "API issues",
                "description": "API related test failures",
                "matchedStatuses": ["failed"],
                "messageRegex": ".*api.*|.*endpoint.*|.*http.*"
            }
        ]

        with open(f"{self.results_dir}/categories.json", "w") as f:
            json.dump(categories, f, indent=2)


class AllureReportUtils:
    """Allureレポートユーティリティクラス"""

    @staticmethod
    def add_test_description(title: str, description: str):
        """テスト説明の追加"""
        allure.dynamic.title(title)
        allure.dynamic.description(description)

    @staticmethod
    def add_feature_and_story(feature: str, story: str):
        """フィーチャーとストーリーの追加"""
        allure.dynamic.feature(feature)
        allure.dynamic.story(story)

    @staticmethod
    def add_severity(severity: str):
        """重要度の設定"""
        allure.dynamic.severity(getattr(allure.severity_level, severity.upper(), allure.severity_level.NORMAL))

    @staticmethod
    def add_test_data(data: Dict[str, Any]):
        """テストデータの添付"""
        allure.attach(
            json.dumps(data, indent=2, ensure_ascii=False),
            name="Test Data",
            attachment_type=allure.attachment_type.JSON
        )

    @staticmethod
    def add_api_request_response(request_data: Dict[str, Any], response_data: Dict[str, Any]):
        """APIリクエスト・レスポンスの添付"""
        allure.attach(
            json.dumps(request_data, indent=2, ensure_ascii=False),
            name="API Request",
            attachment_type=allure.attachment_type.JSON
        )

        allure.attach(
            json.dumps(response_data, indent=2, ensure_ascii=False),
            name="API Response",
            attachment_type=allure.attachment_type.JSON
        )

    @staticmethod
    def add_screenshot(screenshot_path: str, name: str = "Screenshot"):
        """スクリーンショットの添付"""
        if os.path.exists(screenshot_path):
            allure.attach.file(
                screenshot_path,
                name=name,
                attachment_type=allure.attachment_type.PNG
            )

    @staticmethod
    def add_log_file(log_path: str, name: str = "Log"):
        """ログファイルの添付"""
        if os.path.exists(log_path):
            allure.attach.file(
                log_path,
                name=name,
                attachment_type=allure.attachment_type.TEXT
            )

    @staticmethod
    def add_test_step(step_name: str, step_description: str = ""):
        """テストステップの追加"""
        return allure.step(f"{step_name}: {step_description}" if step_description else step_name)

    @staticmethod
    def add_custom_label(label_type: str, label_value: str):
        """カスタムラベルの追加"""
        allure.dynamic.label(label_type, label_value)

    @staticmethod
    def add_issue_link(issue_url: str, issue_name: str = "Related Issue"):
        """課題リンクの追加"""
        allure.dynamic.link(issue_url, name=issue_name, link_type="issue")

    @staticmethod
    def add_test_case_link(test_case_url: str, test_case_id: str):
        """テストケースリンクの追加"""
        allure.dynamic.link(test_case_url, name=f"TestCase-{test_case_id}", link_type="tms")


# カスタムデコレータ
def allure_test_case(feature: str, story: str, severity: str = "normal",
                    title: str = "", description: str = ""):
    """Allureテストケース用デコレータ"""
    def decorator(func):
        func = allure.feature(feature)(func)
        func = allure.story(story)(func)
        func = allure.severity(getattr(allure.severity_level, severity.upper(), allure.severity_level.NORMAL))(func)

        if title:
            func = allure.title(title)(func)

        if description:
            func = allure.description(description)(func)

        return func
    return decorator


def allure_api_test(endpoint: str, method: str = "GET"):
    """API テスト用デコレータ"""
    def decorator(func):
        func = allure.feature("API Tests")(func)
        func = allure.story(f"{method} {endpoint}")(func)
        func = allure.tag("api", method.lower())(func)
        return func
    return decorator


# テストレポート拡張機能
class AllureTestReporter:
    """Allureテストレポーター"""

    def __init__(self):
        self.test_results = []

    def start_test_session(self, session_info: Dict[str, Any]):
        """テストセッション開始"""
        allure.attach(
            json.dumps(session_info, indent=2, ensure_ascii=False),
            name="Test Session Info",
            attachment_type=allure.attachment_type.JSON
        )

    def record_test_result(self, test_name: str, status: str, duration: float,
                          error_message: str = None):
        """テスト結果の記録"""
        result = {
            "test_name": test_name,
            "status": status,
            "duration": duration,
            "timestamp": datetime.now().isoformat(),
            "error_message": error_message
        }

        self.test_results.append(result)

        if error_message:
            allure.attach(
                error_message,
                name="Error Details",
                attachment_type=allure.attachment_type.TEXT
            )

    def generate_summary_report(self):
        """サマリーレポート生成"""
        summary = {
            "total_tests": len(self.test_results),
            "passed": len([r for r in self.test_results if r["status"] == "passed"]),
            "failed": len([r for r in self.test_results if r["status"] == "failed"]),
            "skipped": len([r for r in self.test_results if r["status"] == "skipped"]),
            "total_duration": sum(r["duration"] for r in self.test_results),
            "generated_at": datetime.now().isoformat()
        }

        allure.attach(
            json.dumps(summary, indent=2, ensure_ascii=False),
            name="Test Execution Summary",
            attachment_type=allure.attachment_type.JSON
        )

        return summary

    def add_trend_data(self, previous_results: List[Dict[str, Any]]):
        """トレンドデータの追加"""
        trend_data = {
            "current_execution": self.test_results,
            "historical_data": previous_results,
            "trends": self._calculate_trends(previous_results)
        }

        allure.attach(
            json.dumps(trend_data, indent=2, ensure_ascii=False),
            name="Test Trends",
            attachment_type=allure.attachment_type.JSON
        )

    def _calculate_trends(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """トレンド計算"""
        if not historical_data:
            return {"message": "No historical data available"}

        current_pass_rate = len([r for r in self.test_results if r["status"] == "passed"]) / len(self.test_results) * 100

        # 簡単なトレンド分析
        return {
            "current_pass_rate": current_pass_rate,
            "trend": "improving" if current_pass_rate > 95 else "stable" if current_pass_rate > 85 else "declining",
            "recommendation": "Continue current practices" if current_pass_rate > 95 else "Review failed tests"
        }


# Pytest フック
def pytest_configure(config):
    """Pytest設定フック"""
    allure_config = AllureReportConfig()
    allure_config.setup_allure_environment()
    allure_config.add_test_categories()


def pytest_runtest_setup(item):
    """テスト実行前フック"""
    # テストの詳細情報をAllureに追加
    test_module = item.module.__name__ if item.module else "unknown"
    test_class = item.cls.__name__ if item.cls else "no_class"
    test_method = item.name

    AllureReportUtils.add_custom_label("module", test_module)
    AllureReportUtils.add_custom_label("class", test_class)
    AllureReportUtils.add_custom_label("method", test_method)


def pytest_runtest_makereport(item, call):
    """テスト結果レポート生成フック"""
    if call.when == "call":
        # テスト実行時の詳細情報を追加
        if hasattr(item, "funcargs"):
            test_data = {
                "test_name": item.name,
                "test_arguments": str(item.funcargs),
                "execution_time": call.duration,
                "outcome": call.excinfo.type.__name__ if call.excinfo else "PASSED"
            }
            AllureReportUtils.add_test_data(test_data)


# ユーティリティ関数
def create_allure_report_script():
    """Allureレポート生成スクリプト"""
    script_content = """#!/bin/bash
# Allure レポート生成スクリプト

set -e

echo "🚀 Generating Allure Report..."

# 結果ディレクトリの確認
if [ ! -d "allure-results" ]; then
    echo "❌ allure-results directory not found. Run tests first."
    exit 1
fi

# 前回のレポートをクリーンアップ
if [ -d "allure-report" ]; then
    rm -rf allure-report
fi

# Allureレポート生成
allure generate allure-results --clean --output allure-report

echo "✅ Allure report generated: allure-report/index.html"

# レポートサーバー起動オプション
if [ "$1" = "--serve" ]; then
    echo "🌐 Starting Allure report server..."
    allure serve allure-results
fi
"""

    with open("generate_allure_report.sh", "w") as f:
        f.write(script_content)

    os.chmod("generate_allure_report.sh", 0o755)
    print("✅ Allure report generation script created: generate_allure_report.sh")


if __name__ == "__main__":
    # 単独実行時の設定
    config = AllureReportConfig()
    config.setup_allure_environment()
    config.add_test_categories()
    create_allure_report_script()

    print("🎨 Allure configuration completed!")
    print("📊 Run tests with: pytest --alluredir=allure-results")
    print("📈 Generate report with: ./generate_allure_report.sh")
    print("🌐 Serve report with: ./generate_allure_report.sh --serve")