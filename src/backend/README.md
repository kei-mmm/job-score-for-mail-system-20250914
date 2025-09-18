# Job Matching System Backend

求人マッチングシステムのバックエンドAPI

## 概要

日次40万件の求人マッチング処理と1万通のメール配信を行う高性能システムのバックエンドAPI

## 主な機能

- FastAPI による高性能REST API
- PostgreSQL データベース連携
- バッチ処理システム
- リアルタイム監視機能
- セキュリティ強化機能

## 開発環境

- Python 3.11+
- FastAPI
- PostgreSQL
- Redis
- uv (パッケージマネージャー)

## セットアップ

詳細は [README.uv.md](README.uv.md) を参照してください。

```bash
# uvでセットアップ
uv sync --dev

# 開発サーバー起動
uv run uvicorn app.api.main:app --reload
```

## Docker実行

```bash
# 本番環境
docker-compose up -d

# 開発環境
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d
```