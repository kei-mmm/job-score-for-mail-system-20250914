# テストツール管理統合ガイド

## 概要

このドキュメントでは、求人マッチングシステムのテスト管理ツール統合について説明します。

### 対応ツール

- **TestRail**: テストケース管理・実行結果追跡
- **Jira**: 課題管理・テスト実行追跡
- **Confluence**: テストレポート・ドキュメント管理

## セットアップ

### 1. 設定ファイル

`src/backend/test_management_config.json` を編集してください：

```json
{
  "testrail": {
    "enabled": true,
    "base_url": "https://your-company.testrail.io",
    "username": "your-email@company.com",
    "api_key": "your-api-key",
    "project_id": 1,
    "suite_id": 1
  },
  "jira": {
    "enabled": true,
    "base_url": "https://your-company.atlassian.net",
    "username": "your-email@company.com",
    "api_token": "your-api-token",
    "project_key": "JOBMATCH"
  },
  "confluence": {
    "enabled": true,
    "base_url": "https://your-company.atlassian.net",
    "username": "your-email@company.com",
    "api_token": "your-api-token",
    "space_key": "JOBMATCH",
    "parent_page_id": "123456789"
  }
}
```

### 2. 環境変数設定

GitHub Secretsに以下を設定：

```bash
TESTRAIL_USERNAME=your-email@company.com
TESTRAIL_API_KEY=your-testrail-api-key

JIRA_USERNAME=your-email@company.com
JIRA_API_TOKEN=your-jira-api-token

CONFLUENCE_USERNAME=your-email@company.com
CONFLUENCE_API_TOKEN=your-confluence-api-token
```

## 使用方法

### 手動実行

```bash
cd src/backend

# JUnitテスト結果から統合実行
python scripts/test_management_integration.py \
    --junit-file test-results.xml \
    --config test_management_config.json

# ドライラン（結果を送信せずにテスト）
python scripts/test_management_integration.py \
    --junit-file test-results.xml \
    --config test_management_config.json \
    --dry-run
```

### CI/CD統合

GitHub Actionsワークフローが自動的に：

1. テスト結果を収集
2. 各ツールに結果を送信
3. 統合レポートを生成

### 機能詳細

#### TestRail統合

- **自動テスト実行作成**: テストスイートに基づいて新しいテスト実行を作成
- **結果マッピング**: JUnitステータスをTestRailステータスに変換
- **実行時間記録**: 各テストケースの実行時間を記録
- **自動クローズ**: 全結果送信後にテスト実行を自動クローズ

#### Jira統合

- **課題自動作成**: テスト実行結果に基づいて課題を作成
- **失敗時の詳細記録**: 失敗したテストの詳細情報を課題に記録
- **ステータス管理**: テスト結果に応じた課題ステータスの設定
- **コメント追加**: 追加情報やフォローアップをコメントとして記録

#### Confluence統合

- **テストレポートページ**: 包括的なテストレポートページを自動生成
- **HTMLテーブル**: 見やすい表形式でテスト結果を表示
- **統計情報**: パスレート、実行時間などの統計情報
- **推奨事項**: 結果に基づいた改善提案

## API仕様

### TestResult データクラス

```python
@dataclass
class TestResult:
    test_id: str                    # テストID
    test_name: str                  # テスト名
    status: str                     # passed, failed, skipped, blocked
    execution_time: float           # 実行時間（秒）
    error_message: Optional[str]    # エラーメッセージ
    test_case_id: Optional[str]     # TestRailテストケースID
    test_suite: Optional[str]       # 所属テストスイート
    timestamp: Optional[str]        # 実行タイムスタンプ
```

### TestSuite データクラス

```python
@dataclass
class TestSuite:
    suite_id: str                   # スイートID
    suite_name: str                 # スイート名
    total_tests: int                # 総テスト数
    passed_tests: int               # 成功テスト数
    failed_tests: int               # 失敗テスト数
    skipped_tests: int              # スキップテスト数
    execution_time: float           # 総実行時間
    test_results: List[TestResult]  # 個別テスト結果
```

## カスタマイズ

### ステータスマッピング

TestRailのカスタムステータスを使用する場合：

```python
# TestRailIntegration クラス内
status_mapping = {
    'passed': 1,     # Passed
    'failed': 5,     # Failed
    'skipped': 2,    # Blocked
    'blocked': 2,    # Blocked
    'custom': 7      # Custom Status
}
```

### テンプレートカスタマイズ

設定ファイルのテンプレートセクションを編集：

```json
{
  "templates": {
    "testrail_run_name": "リリース {version} - {timestamp}",
    "jira_issue_summary": "テスト実行結果: {suite_name} - {date}",
    "confluence_page_title": "テストレポート: {suite_name} ({date})"
  }
}
```

## トラブルシューティング

### よくある問題

#### 認証エラー

```
❌ TestRail API error: 401 Unauthorized
```

**解決策**:
- APIキーが正しいことを確認
- ユーザーに適切な権限があることを確認
- Base URLが正しいことを確認

#### API制限エラー

```
❌ Jira API error: 429 Too Many Requests
```

**解決策**:
- APIリクエスト間隔を調整
- レート制限設定を確認
- バッチサイズを小さくする

#### ネットワークエラー

```
❌ Confluence integration failed: Connection timeout
```

**解決策**:
- ネットワーク接続を確認
- プロキシ設定を確認
- ファイアウォール設定を確認

### デバッグ方法

#### ログ出力の有効化

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

#### ドライランでの検証

```bash
python scripts/test_management_integration.py \
    --junit-file test-results.xml \
    --dry-run
```

#### 設定ファイルの検証

```bash
python -c "
import json
with open('test_management_config.json') as f:
    config = json.load(f)
    print(json.dumps(config, indent=2))
"
```

## 品質ゲート

設定ファイルで品質ゲートを定義：

```json
{
  "quality_gates": {
    "min_pass_rate": 80.0,          # 最小成功率（%）
    "max_failed_tests": 10,         # 最大失敗テスト数
    "max_execution_time": 600,      # 最大実行時間（秒）
    "required_coverage": 70.0       # 必要カバレッジ（%）
  }
}
```

品質ゲートに違反した場合、自動的に：
- Jiraに高優先度課題を作成
- Confluenceに警告を追加
- CI/CDパイプラインを失敗させる

## 拡張性

### 新しいツールの追加

1. 新しい統合クラスを作成
2. `TestManagementIntegrator` に統合を追加
3. 設定ファイルに新しいセクションを追加
4. GitHub Actionsワークフローを更新

### カスタムレポート形式

```python
def custom_report_generator(test_suite: TestSuite) -> str:
    # カスタムレポート生成ロジック
    return custom_report_content
```

## セキュリティ考慮事項

- API認証情報は環境変数で管理
- 機密情報をテスト結果に含めない
- HTTPS通信の使用を推奨
- アクセス権限の最小化

## メンテナンス

### 定期的なタスク

- API認証情報の更新
- 統合ログの確認
- パフォーマンスメトリクスの監視
- エラーレートの追跡

### 更新時の注意点

- API仕様変更への対応
- 設定ファイル形式の互換性
- 依存関係の更新
- テストケースの追加

## 参考リンク

- [TestRail API Documentation](https://www.gurock.com/testrail/docs/api)
- [Jira REST API](https://developer.atlassian.com/cloud/jira/platform/rest/v3/)
- [Confluence REST API](https://developer.atlassian.com/cloud/confluence/rest/v1/)
- [GitHub Actions Workflow Syntax](https://docs.github.com/en/actions/using-workflows/workflow-syntax-for-github-actions)