# UV Package Manager Setup Guide

このプロジェクトはuvを使用したPythonパッケージ管理に移行しました。

## 📦 uvとは

uvは高速で現代的なPythonパッケージマネージャーです：
- **高速**: pipより10-100倍高速
- **確実**: ロックファイルによる再現可能な環境
- **シンプル**: 統一されたツールチェーン

## 🚀 開発環境セットアップ

### 1. uvのインストール

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# pipからインストール
pip install uv
```

### 2. プロジェクトのセットアップ

```bash
# プロジェクトディレクトリに移動
cd src/backend

# Python環境作成・依存関係インストール
uv sync

# 開発依存関係も含めてインストール
uv sync --dev
```

### 3. 仮想環境の活性化

```bash
# 仮想環境を活性化
source .venv/bin/activate  # Linux/macOS
# または
.venv\Scripts\activate.bat  # Windows

# または uv run で直接実行
uv run python --version
uv run uvicorn app.api.main:app --reload
```

## 🛠️ 日常的なコマンド

### 依存関係管理

```bash
# 新しいパッケージを追加
uv add fastapi

# 開発用パッケージを追加
uv add --dev pytest

# パッケージを削除
uv remove requests

# 依存関係を更新
uv sync --upgrade

# ロックファイルのみ更新
uv lock
```

### アプリケーション実行

```bash
# 開発サーバー起動
uv run uvicorn app.api.main:app --reload

# テスト実行
uv run pytest

# コード品質チェック
uv run black .
uv run flake8 .
uv run mypy .

# バッチ処理実行
uv run python -m app.batch.daily_batch
```

### パッケージ情報確認

```bash
# インストール済みパッケージ一覧
uv list

# 依存関係ツリー表示
uv tree

# パッケージ情報表示
uv show fastapi
```

## 📁 プロジェクト構造

```
src/backend/
├── pyproject.toml          # プロジェクト設定・依存関係定義
├── uv.lock                 # ロックファイル（正確なバージョン）
├── .python-version         # Python バージョン指定
├── requirements.txt        # 後方互換性用（Docker向け）
├── requirements-test.txt   # 後方互換性用（Docker向け）
├── .venv/                  # 仮想環境（uv管理）
└── app/                    # アプリケーションコード
```

## 🐋 Docker統合

### マルチステージビルド

Dockerfileは本番・開発環境用のマルチステージビルドに対応：

```bash
# 開発環境でビルド
docker build --target development -t job-matching-dev .

# 本番環境でビルド
docker build --target production -t job-matching-prod .
```

### Docker Compose

```bash
# 開発環境（uvベース）
docker-compose -f docker-compose.yml -f docker-compose.override.yml up

# 本番環境
docker-compose up
```

## 🔄 移行作業

### 既存環境からの移行

```bash
# 古い仮想環境を削除
rm -rf venv/

# uvで新しい環境作成
uv sync --dev

# 依存関係のロック
uv lock
```

### requirements.txt の更新

```bash
# 本番依存関係をエクスポート
uv export --no-dev > requirements.txt

# 開発依存関係もエクスポート
uv export > requirements-dev.txt
```

## 📋 pyproject.toml の構造

```toml
[project]
name = "job-matching-system"
dependencies = [
    "fastapi>=0.104.1,<0.105.0",
    # ... 本番依存関係
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.3,<8.0.0",
    # ... 開発依存関係
]
test = [
    # ... テスト依存関係
]
docs = [
    # ... ドキュメント依存関係
]

[tool.uv]
dev-dependencies = [
    # ... uv固有の開発依存関係
]
```

## 🚨 トラブルシューティング

### よくある問題

1. **ロックファイルの競合**
   ```bash
   # ロックファイルを再生成
   rm uv.lock
   uv lock
   ```

2. **依存関係の解決エラー**
   ```bash
   # 制約を緩和して再解決
   uv sync --resolution lowest-direct
   ```

3. **キャッシュの問題**
   ```bash
   # キャッシュクリア
   uv cache clean
   ```

### パフォーマンス最適化

```bash
# 並列インストール有効化
export UV_CONCURRENT_DOWNLOADS=10

# キャッシュディレクトリ指定
export UV_CACHE_DIR=/tmp/uv-cache
```

## 🔄 CI/CD統合

### GitHub Actions

```yaml
- name: Install uv
  uses: astral-sh/setup-uv@v1

- name: Install dependencies
  run: uv sync --frozen

- name: Run tests
  run: uv run pytest
```

## 📊 移行の利点

| 項目 | pip | uv |
|------|-----|-----|
| インストール速度 | 標準 | 10-100倍高速 |
| 依存関係解決 | 基本的 | 高度なリゾルバー |
| ロックファイル | 手動 | 自動生成 |
| 仮想環境管理 | 別ツール | 統合 |
| Python バージョン | 別管理 | 統合管理 |

## 📝 次のステップ

1. 開発チームにuv使用法を共有
2. CI/CDパイプラインをuv対応に更新
3. 依存関係更新プロセスの確立
4. パフォーマンス改善の検証

---

詳細な情報は [uv公式ドキュメント](https://docs.astral.sh/uv/) を参照してください。