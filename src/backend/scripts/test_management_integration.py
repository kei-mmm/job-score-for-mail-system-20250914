#!/usr/bin/env python3
"""
テストツール統合管理スクリプト
T020: テストツール管理(TestRail/Jira/Confluence)の実装

TestRail、Jira、Confluenceとの連携機能
"""

import json
import os
import requests
import base64
from datetime import datetime
from typing import Dict, List, Any, Optional
import argparse
from dataclasses import dataclass, asdict
import xml.etree.ElementTree as ET


@dataclass
class TestResult:
    """テスト結果データクラス"""
    test_id: str
    test_name: str
    status: str  # passed, failed, skipped, blocked
    execution_time: float
    error_message: Optional[str] = None
    test_case_id: Optional[str] = None
    test_suite: Optional[str] = None
    timestamp: Optional[str] = None


@dataclass
class TestSuite:
    """テストスイートデータクラス"""
    suite_id: str
    suite_name: str
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    execution_time: float
    test_results: List[TestResult]


class TestRailIntegration:
    """TestRail API統合クラス"""

    def __init__(self, base_url: str, username: str, api_key: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.api_key = api_key
        self.headers = self._get_headers()

    def _get_headers(self):
        """認証ヘッダーを取得"""
        auth_string = f"{self.username}:{self.api_key}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

        return {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/json'
        }

    def _api_request(self, method: str, endpoint: str, data: Optional[Dict] = None):
        """API リクエスト実行"""
        url = f"{self.base_url}/index.php?/api/v2{endpoint}"

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"❌ TestRail API error: {e}")
            return None

    def create_test_run(self, project_id: int, suite_id: int, name: str,
                       description: str = "", include_all: bool = True) -> Optional[Dict]:
        """テスト実行の作成"""
        data = {
            "suite_id": suite_id,
            "name": name,
            "description": description,
            "include_all": include_all
        }

        result = self._api_request('POST', f'/add_run/{project_id}', data)
        if result:
            print(f"✅ TestRail test run created: {result.get('id')}")
        return result

    def add_test_results(self, run_id: int, test_results: List[TestResult]) -> bool:
        """テスト結果の追加"""
        # TestRailのステータスマッピング
        status_mapping = {
            'passed': 1,    # Passed
            'failed': 5,    # Failed
            'skipped': 2,   # Blocked (スキップに相当)
            'blocked': 2    # Blocked
        }

        results_data = []
        for result in test_results:
            test_data = {
                "test_id": result.test_case_id or result.test_id,
                "status_id": status_mapping.get(result.status, 3),  # デフォルト: Retest
                "comment": f"Execution time: {result.execution_time:.3f}s",
                "elapsed": f"{int(result.execution_time)}s"
            }

            if result.error_message:
                test_data["comment"] += f"\nError: {result.error_message}"

            results_data.append(test_data)

        data = {"results": results_data}
        result = self._api_request('POST', f'/add_results_for_run/{run_id}', data)

        if result:
            print(f"✅ Added {len(results_data)} test results to TestRail run {run_id}")
            return True
        return False

    def get_test_cases(self, project_id: int, suite_id: int) -> List[Dict]:
        """テストケース一覧取得"""
        result = self._api_request('GET', f'/get_cases/{project_id}&suite_id={suite_id}')
        return result or []

    def close_test_run(self, run_id: int) -> bool:
        """テスト実行のクローズ"""
        result = self._api_request('POST', f'/close_run/{run_id}')
        if result:
            print(f"✅ TestRail run {run_id} closed")
            return True
        return False


class JiraIntegration:
    """Jira API統合クラス"""

    def __init__(self, base_url: str, username: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.headers = self._get_headers()

    def _get_headers(self):
        """認証ヘッダーを取得"""
        auth_string = f"{self.username}:{self.api_token}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

        return {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

    def _api_request(self, method: str, endpoint: str, data: Optional[Dict] = None):
        """API リクエスト実行"""
        url = f"{self.base_url}/rest/api/3{endpoint}"

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"❌ Jira API error: {e}")
            return None

    def create_test_execution_issue(self, project_key: str, test_suite: TestSuite) -> Optional[str]:
        """テスト実行課題の作成"""
        summary = f"Test Execution: {test_suite.suite_name} - {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        # 実行結果サマリー
        description = f"""
*Test Execution Summary*

*Test Suite:* {test_suite.suite_name}
*Total Tests:* {test_suite.total_tests}
*Passed:* {test_suite.passed_tests} ✅
*Failed:* {test_suite.failed_tests} ❌
*Skipped:* {test_suite.skipped_tests} ⏭️
*Execution Time:* {test_suite.execution_time:.2f}s

*Test Results:*
{self._format_test_results_for_jira(test_suite.test_results)}
"""

        data = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": {
                    "type": "doc",
                    "version": 1,
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": description}
                            ]
                        }
                    ]
                },
                "issuetype": {"name": "Task"},
                "priority": {"name": "Medium"}
            }
        }

        if test_suite.failed_tests > 0:
            data["fields"]["priority"] = {"name": "High"}

        result = self._api_request('POST', '/issue', data)
        if result:
            issue_key = result.get('key')
            print(f"✅ Jira issue created: {issue_key}")
            return issue_key
        return None

    def _format_test_results_for_jira(self, test_results: List[TestResult]) -> str:
        """Jira用テスト結果フォーマット"""
        failed_tests = [r for r in test_results if r.status == 'failed']

        if not failed_tests:
            return "All tests passed! 🎉"

        result_text = "Failed Tests:\n"
        for test in failed_tests[:10]:  # 最初の10件のみ
            result_text += f"• {test.test_name}: {test.error_message or 'Unknown error'}\n"

        if len(failed_tests) > 10:
            result_text += f"... and {len(failed_tests) - 10} more failed tests\n"

        return result_text

    def add_comment_to_issue(self, issue_key: str, comment: str) -> bool:
        """課題にコメント追加"""
        data = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {"type": "text", "text": comment}
                        ]
                    }
                ]
            }
        }

        result = self._api_request('POST', f'/issue/{issue_key}/comment', data)
        if result:
            print(f"✅ Comment added to Jira issue {issue_key}")
            return True
        return False

    def update_issue_status(self, issue_key: str, status: str) -> bool:
        """課題ステータス更新"""
        # ステータス遷移のマッピング（プロジェクト固有の設定が必要）
        transitions = self._api_request('GET', f'/issue/{issue_key}/transitions')

        if not transitions:
            return False

        status_id = None
        for transition in transitions.get('transitions', []):
            if transition['to']['name'].lower() == status.lower():
                status_id = transition['id']
                break

        if status_id:
            data = {"transition": {"id": status_id}}
            result = self._api_request('POST', f'/issue/{issue_key}/transitions', data)
            if result:
                print(f"✅ Jira issue {issue_key} status updated to {status}")
                return True

        return False


class ConfluenceIntegration:
    """Confluence API統合クラス"""

    def __init__(self, base_url: str, username: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.headers = self._get_headers()

    def _get_headers(self):
        """認証ヘッダーを取得"""
        auth_string = f"{self.username}:{self.api_token}"
        auth_bytes = auth_string.encode('ascii')
        auth_b64 = base64.b64encode(auth_bytes).decode('ascii')

        return {
            'Authorization': f'Basic {auth_b64}',
            'Content-Type': 'application/json'
        }

    def _api_request(self, method: str, endpoint: str, data: Optional[Dict] = None):
        """API リクエスト実行"""
        url = f"{self.base_url}/wiki/rest/api{endpoint}"

        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=self.headers)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=self.headers, json=data)
            elif method.upper() == 'PUT':
                response = requests.put(url, headers=self.headers, json=data)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"❌ Confluence API error: {e}")
            return None

    def create_test_report_page(self, space_key: str, parent_page_id: str,
                               test_suite: TestSuite) -> Optional[str]:
        """テストレポートページ作成"""
        title = f"Test Report: {test_suite.suite_name} - {datetime.now().strftime('%Y-%m-%d')}"

        # Confluence用HTMLコンテンツ生成
        content = self._generate_confluence_content(test_suite)

        data = {
            "type": "page",
            "title": title,
            "space": {"key": space_key},
            "ancestors": [{"id": parent_page_id}],
            "body": {
                "storage": {
                    "value": content,
                    "representation": "storage"
                }
            }
        }

        result = self._api_request('POST', '/content', data)
        if result:
            page_id = result.get('id')
            page_url = f"{self.base_url}/wiki/spaces/{space_key}/pages/{page_id}"
            print(f"✅ Confluence test report created: {page_url}")
            return page_id
        return None

    def _generate_confluence_content(self, test_suite: TestSuite) -> str:
        """Confluence用コンテンツ生成"""
        # パフォーマンス計算
        pass_rate = (test_suite.passed_tests / test_suite.total_tests * 100) if test_suite.total_tests > 0 else 0

        content = f"""
<h1>Test Execution Report</h1>

<h2>Summary</h2>
<table>
<tr><th>Metric</th><th>Value</th></tr>
<tr><td>Test Suite</td><td>{test_suite.suite_name}</td></tr>
<tr><td>Execution Date</td><td>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</td></tr>
<tr><td>Total Tests</td><td>{test_suite.total_tests}</td></tr>
<tr><td>Passed</td><td style="color: green;">{test_suite.passed_tests} ✅</td></tr>
<tr><td>Failed</td><td style="color: red;">{test_suite.failed_tests} ❌</td></tr>
<tr><td>Skipped</td><td style="color: orange;">{test_suite.skipped_tests} ⏭️</td></tr>
<tr><td>Pass Rate</td><td>{pass_rate:.1f}%</td></tr>
<tr><td>Execution Time</td><td>{test_suite.execution_time:.2f}s</td></tr>
</table>

<h2>Test Results</h2>
<table>
<tr><th>Test Name</th><th>Status</th><th>Time (s)</th><th>Notes</th></tr>
"""

        for result in test_suite.test_results:
            status_emoji = {
                'passed': '✅',
                'failed': '❌',
                'skipped': '⏭️',
                'blocked': '🚫'
            }.get(result.status, '❓')

            content += f"""
<tr>
<td>{result.test_name}</td>
<td>{status_emoji} {result.status.title()}</td>
<td>{result.execution_time:.3f}</td>
<td>{result.error_message or ''}</td>
</tr>
"""

        content += """
</table>

<h2>Analysis</h2>
"""

        if test_suite.failed_tests > 0:
            content += f"""
<p><strong>⚠️ Test Failures Detected ({test_suite.failed_tests} tests failed)</strong></p>
<p>Please review the failed tests and take appropriate action:</p>
<ul>
<li>Check error messages for root cause analysis</li>
<li>Verify test environment setup</li>
<li>Review recent code changes that might have caused failures</li>
<li>Update test cases if requirements have changed</li>
</ul>
"""
        else:
            content += """
<p><strong>🎉 All Tests Passed!</strong></p>
<p>Great job! All test cases executed successfully.</p>
"""

        content += f"""
<h2>Recommendations</h2>
<ul>
<li>Monitor test execution trends</li>
<li>{"Investigate and fix failing tests" if test_suite.failed_tests > 0 else "Consider adding more edge case tests"}</li>
<li>Review test coverage metrics</li>
<li>Update test documentation as needed</li>
</ul>

<p><em>Report generated automatically on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</em></p>
"""

        return content

    def update_page_content(self, page_id: str, new_content: str, title: str) -> bool:
        """ページコンテンツ更新"""
        # 既存ページ情報取得
        page_info = self._api_request('GET', f'/content/{page_id}?expand=version')
        if not page_info:
            return False

        version = page_info['version']['number'] + 1

        data = {
            "version": {"number": version},
            "title": title,
            "type": "page",
            "body": {
                "storage": {
                    "value": new_content,
                    "representation": "storage"
                }
            }
        }

        result = self._api_request('PUT', f'/content/{page_id}', data)
        if result:
            print(f"✅ Confluence page {page_id} updated")
            return True
        return False


class TestManagementIntegrator:
    """テスト管理統合クラス"""

    def __init__(self, config_file: str = "test_management_config.json"):
        self.config = self._load_config(config_file)
        self.testrail = None
        self.jira = None
        self.confluence = None
        self._initialize_integrations()

    def _load_config(self, config_file: str) -> Dict:
        """設定ファイル読み込み"""
        default_config = {
            "testrail": {
                "enabled": False,
                "base_url": "",
                "username": "",
                "api_key": "",
                "project_id": 1,
                "suite_id": 1
            },
            "jira": {
                "enabled": False,
                "base_url": "",
                "username": "",
                "api_token": "",
                "project_key": "TEST"
            },
            "confluence": {
                "enabled": False,
                "base_url": "",
                "username": "",
                "api_token": "",
                "space_key": "TEST",
                "parent_page_id": ""
            }
        }

        if os.path.exists(config_file):
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return {**default_config, **config}
        else:
            # デフォルト設定ファイル作成
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, indent=2)
            print(f"📄 Default config created: {config_file}")
            return default_config

    def _initialize_integrations(self):
        """統合サービス初期化"""
        if self.config['testrail']['enabled']:
            self.testrail = TestRailIntegration(
                self.config['testrail']['base_url'],
                self.config['testrail']['username'],
                self.config['testrail']['api_key']
            )

        if self.config['jira']['enabled']:
            self.jira = JiraIntegration(
                self.config['jira']['base_url'],
                self.config['jira']['username'],
                self.config['jira']['api_token']
            )

        if self.config['confluence']['enabled']:
            self.confluence = ConfluenceIntegration(
                self.config['confluence']['base_url'],
                self.config['confluence']['username'],
                self.config['confluence']['api_token']
            )

    def parse_junit_results(self, junit_file: str) -> TestSuite:
        """JUnit結果ファイルの解析"""
        tree = ET.parse(junit_file)
        root = tree.getroot()

        # TestSuite要素を取得
        testsuite = root if root.tag == 'testsuite' else root.find('testsuite')

        if testsuite is None:
            raise ValueError("No testsuite element found in JUnit XML")

        suite_name = testsuite.get('name', 'Unknown Suite')
        total_tests = int(testsuite.get('tests', 0))
        failures = int(testsuite.get('failures', 0))
        errors = int(testsuite.get('errors', 0))
        skipped = int(testsuite.get('skipped', 0))
        execution_time = float(testsuite.get('time', 0))

        failed_tests = failures + errors
        passed_tests = total_tests - failed_tests - skipped

        # 個別テスト結果
        test_results = []
        for testcase in testsuite.findall('testcase'):
            test_name = testcase.get('name')
            classname = testcase.get('classname', '')
            time = float(testcase.get('time', 0))

            # ステータス判定
            status = 'passed'
            error_message = None

            if testcase.find('failure') is not None:
                status = 'failed'
                failure_elem = testcase.find('failure')
                error_message = failure_elem.get('message', '')
            elif testcase.find('error') is not None:
                status = 'failed'
                error_elem = testcase.find('error')
                error_message = error_elem.get('message', '')
            elif testcase.find('skipped') is not None:
                status = 'skipped'

            test_result = TestResult(
                test_id=f"{classname}.{test_name}",
                test_name=test_name,
                status=status,
                execution_time=time,
                error_message=error_message,
                test_suite=suite_name,
                timestamp=datetime.now().isoformat()
            )
            test_results.append(test_result)

        return TestSuite(
            suite_id=suite_name,
            suite_name=suite_name,
            total_tests=total_tests,
            passed_tests=passed_tests,
            failed_tests=failed_tests,
            skipped_tests=skipped,
            execution_time=execution_time,
            test_results=test_results
        )

    def publish_test_results(self, test_suite: TestSuite) -> Dict[str, Any]:
        """テスト結果を各ツールに発行"""
        results = {
            'testrail': {'success': False, 'run_id': None},
            'jira': {'success': False, 'issue_key': None},
            'confluence': {'success': False, 'page_id': None}
        }

        # TestRail連携
        if self.testrail:
            try:
                # テスト実行作成
                run_name = f"Automated Test Run - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                run_result = self.testrail.create_test_run(
                    self.config['testrail']['project_id'],
                    self.config['testrail']['suite_id'],
                    run_name,
                    f"Test suite: {test_suite.suite_name}"
                )

                if run_result:
                    run_id = run_result['id']
                    # テスト結果追加
                    if self.testrail.add_test_results(run_id, test_suite.test_results):
                        self.testrail.close_test_run(run_id)
                        results['testrail'] = {'success': True, 'run_id': run_id}

            except Exception as e:
                print(f"❌ TestRail integration failed: {e}")

        # Jira連携
        if self.jira:
            try:
                issue_key = self.jira.create_test_execution_issue(
                    self.config['jira']['project_key'],
                    test_suite
                )
                if issue_key:
                    results['jira'] = {'success': True, 'issue_key': issue_key}

            except Exception as e:
                print(f"❌ Jira integration failed: {e}")

        # Confluence連携
        if self.confluence:
            try:
                page_id = self.confluence.create_test_report_page(
                    self.config['confluence']['space_key'],
                    self.config['confluence']['parent_page_id'],
                    test_suite
                )
                if page_id:
                    results['confluence'] = {'success': True, 'page_id': page_id}

            except Exception as e:
                print(f"❌ Confluence integration failed: {e}")

        return results


def main():
    parser = argparse.ArgumentParser(description="Test Management Integration")
    parser.add_argument("--junit-file", required=True,
                       help="JUnit XML test results file")
    parser.add_argument("--config", default="test_management_config.json",
                       help="Configuration file")
    parser.add_argument("--dry-run", action="store_true",
                       help="Parse results but don't publish to external tools")

    args = parser.parse_args()

    if not os.path.exists(args.junit_file):
        print(f"❌ JUnit file not found: {args.junit_file}")
        return 1

    # 統合処理
    integrator = TestManagementIntegrator(args.config)

    # JUnit結果解析
    try:
        test_suite = integrator.parse_junit_results(args.junit_file)
        print(f"📊 Parsed test results: {test_suite.total_tests} tests, {test_suite.passed_tests} passed, {test_suite.failed_tests} failed")

    except Exception as e:
        print(f"❌ Failed to parse JUnit results: {e}")
        return 1

    # 結果発行
    if not args.dry_run:
        results = integrator.publish_test_results(test_suite)

        print("\n📤 Test results published:")
        for tool, result in results.items():
            if result['success']:
                print(f"  ✅ {tool.title()}: Success")
                if 'run_id' in result and result['run_id']:
                    print(f"     Run ID: {result['run_id']}")
                if 'issue_key' in result and result['issue_key']:
                    print(f"     Issue: {result['issue_key']}")
                if 'page_id' in result and result['page_id']:
                    print(f"     Page ID: {result['page_id']}")
            else:
                print(f"  ❌ {tool.title()}: Failed or disabled")

    else:
        print("🧪 Dry run completed - no results published")

    # サマリーレポート保存
    summary_report = {
        'timestamp': datetime.now().isoformat(),
        'test_suite': asdict(test_suite),
        'integration_results': results if not args.dry_run else {},
        'dry_run': args.dry_run
    }

    with open('test_management_report.json', 'w', encoding='utf-8') as f:
        json.dump(summary_report, f, ensure_ascii=False, indent=2)

    print("📄 Integration report saved: test_management_report.json")
    return 0


if __name__ == "__main__":
    exit(main())