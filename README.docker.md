# Docker実行ガイド - 求人マッチングシステム

このガイドでは、Docker Composeを使用して求人マッチングシステムを実行する方法を説明します。

## 📋 前提条件

- Docker Desktop（20.10.0以上）
- Docker Compose（v2.0以上）
- 最低8GB RAM推奨

## 🚀 クイックスタート

### 1. 環境変数設定

```bash
# 環境変数ファイルをコピー
cp .env.example .env.local

# 必要に応じて編集
vim .env.local
```

### 2. システム起動（本番環境）

```bash
# 全サービス起動
docker-compose up -d

# ログ確認
docker-compose logs -f
```

### 3. システム起動（開発環境）

```bash
# 開発モードで起動（ホットリロード有効）
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d

# 特定サービスのみ起動
docker-compose up -d database redis
docker-compose up backend  # フォアグラウンドで起動
```

## 🏗️ サービス構成

| サービス | ポート | 説明 |
|---------|-------|------|
| frontend | 3000 | Next.js フロントエンド |
| backend | 8000 | FastAPI バックエンド |
| database | 5432 | PostgreSQL データベース |
| redis | 6379 | Redis キャッシュ |
| batch | - | バッチ処理（cron） |
| prometheus | 9090 | メトリクス収集 |
| grafana | 3001 | 監視ダッシュボード |

## 📁 ディレクトリ構成

```
project/
├── docker-compose.yml              # メイン設定
├── docker-compose.override.yml     # 開発環境オーバーライド
├── .env.example                    # 環境変数テンプレート
├── src/
│   ├── backend/
│   │   ├── Dockerfile              # バックエンド
│   │   ├── Dockerfile.batch        # バッチ処理
│   │   └── .dockerignore
│   ├── frontend/
│   │   ├── Dockerfile              # フロントエンド
│   │   └── .dockerignore
│   └── database/
│       ├── Dockerfile              # データベース
│       ├── init-db.sh              # 初期化スクリプト
│       ├── postgresql.conf         # PostgreSQL設定
│       └── pg_hba.conf             # 認証設定
├── logs/                           # ログファイル
├── data/                           # データファイル
└── monitoring/                     # 監視設定
```

## 🔧 運用コマンド

### 基本操作

```bash
# サービス状態確認
docker-compose ps

# ログ確認
docker-compose logs -f [service_name]

# サービス再起動
docker-compose restart [service_name]

# 停止
docker-compose down

# 完全削除（ボリューム含む）
docker-compose down -v --remove-orphans
```

### データベース操作

```bash
# データベースコンテナに接続
docker-compose exec database psql -U postgres -d job_matching_system

# データベースバックアップ
docker-compose exec database pg_dump -U postgres job_matching_system > backup.sql

# データベース復元
docker-compose exec -T database psql -U postgres -d job_matching_system < backup.sql
```

### バッチ処理操作

```bash
# バッチコンテナに接続
docker-compose exec batch bash

# 手動バッチ実行
docker-compose exec batch /app/scripts/run_batch.sh daily_full

# バッチログ確認
docker-compose exec batch tail -f /app/logs/batch_*.log
```

## 🔍 ヘルスチェック

各サービスのヘルスチェック用エンドポイント：

```bash
# フロントエンド
curl http://localhost:3000/api/health

# バックエンド
curl http://localhost:8000/health

# データベース
docker-compose exec database pg_isready -U postgres

# Redis
docker-compose exec redis redis-cli ping
```

## 📊 監視とメトリクス

### Prometheus（メトリクス収集）
- URL: http://localhost:9090
- 各サービスのメトリクスを収集

### Grafana（ダッシュボード）
- URL: http://localhost:3001
- ユーザー: admin / admin
- 事前設定されたダッシュボードでシステム監視

## 🛠️ トラブルシューティング

### 一般的な問題

1. **ポートの競合**
   ```bash
   # 使用中のポートを確認
   lsof -i :3000
   netstat -tulpn | grep :8000
   ```

2. **メモリ不足**
   ```bash
   # Docker Desktop のリソース設定を確認
   # メモリを8GB以上に設定
   ```

3. **ボリュームの権限問題**
   ```bash
   # ボリュームを削除して再作成
   docker-compose down -v
   docker-compose up -d
   ```

### ログレベル調整

```bash
# デバッグモードで起動
LOG_LEVEL=DEBUG docker-compose up

# 特定サービスのログレベル変更
docker-compose exec backend env LOG_LEVEL=DEBUG uvicorn --reload app.api.main:app
```

### パフォーマンス最適化

```bash
# イメージビルド時間短縮
docker-compose build --parallel

# キャッシュクリア
docker system prune -a
docker volume prune
```

## 🔒 セキュリティ

### 本番環境での注意点

1. **環境変数の設定**
   - `SECRET_KEY`、`JWT_SECRET_KEY`を本番用に変更
   - `POSTGRES_PASSWORD`を強力なパスワードに変更

2. **ネットワークセキュリティ**
   - 必要なポートのみ公開
   - ファイアウォール設定

3. **ボリュームの暗号化**
   ```bash
   # 本番環境では暗号化されたボリュームを使用
   ```

## 📈 スケールアウト

```bash
# サービスのスケール
docker-compose up -d --scale backend=3
docker-compose up -d --scale batch=2

# ロードバランサー設定（nginx等）が必要
```

## 💾 バックアップ戦略

```bash
# 自動バックアップスクリプト
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)

# データベースバックアップ
docker-compose exec -T database pg_dump -U postgres job_matching_system > backup_db_${DATE}.sql

# ボリュームバックアップ
docker run --rm -v job-matching-system_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_data_${DATE}.tar.gz -C /data .
```

## 🚀 本番デプロイ

```bash
# 本番環境用設定
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# ゼロダウンタイム更新
docker-compose pull
docker-compose up -d --no-deps --build backend
docker-compose up -d --no-deps --build frontend
```

---

## 📞 サポート

問題が発生した場合：

1. ログの確認: `docker-compose logs -f`
2. システム状態の確認: `docker-compose ps`
3. リソース使用量の確認: `docker stats`

詳細な問題解決については、プロジェクトのIssueトラッカーを参照してください。