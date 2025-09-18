# Job Matching System - Docker Management
# 求人マッチングシステム Docker管理用Makefile

.PHONY: help build up down restart logs clean test backup health

# デフォルトターゲット
help: ## このヘルプメッセージを表示
	@echo "Job Matching System - Docker Commands"
	@echo "======================================"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# === Environment Setup ===
setup: ## 初回環境セットアップ
	@echo "Setting up Job Matching System..."
	@cp .env.example .env.local
	@mkdir -p logs/{backend,frontend,database,batch,redis}
	@mkdir -p data/{batch,uploads}
	@echo "Environment setup completed. Please edit .env.local with your settings."

# === Build Commands ===
build: ## 全イメージをビルド
	@echo "Building all images..."
	@docker-compose build --parallel

build-no-cache: ## キャッシュなしで全イメージをビルド
	@echo "Building all images without cache..."
	@docker-compose build --no-cache --parallel

# === Service Management ===
up: ## 本番環境で全サービス起動
	@echo "Starting all services in production mode..."
	@docker-compose up -d

up-dev: ## 開発環境で全サービス起動（ホットリロード有効）
	@echo "Starting all services in development mode..."
	@docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d

up-fg: ## フォアグラウンドで起動（ログ出力）
	@echo "Starting all services in foreground..."
	@docker-compose up

down: ## 全サービス停止
	@echo "Stopping all services..."
	@docker-compose down

down-clean: ## 全サービス停止・ボリューム削除
	@echo "Stopping all services and removing volumes..."
	@docker-compose down -v --remove-orphans

restart: ## 全サービス再起動
	@echo "Restarting all services..."
	@docker-compose restart

# === Individual Service Management ===
up-db: ## データベースのみ起動
	@docker-compose up -d database redis

up-backend: ## バックエンドのみ起動
	@docker-compose up -d database redis
	@docker-compose up backend

up-frontend: ## フロントエンドのみ起動
	@docker-compose up frontend

up-batch: ## バッチ処理のみ起動
	@docker-compose up -d database redis
	@docker-compose up batch

# === Logs ===
logs: ## 全サービスのログ表示
	@docker-compose logs -f

logs-backend: ## バックエンドログ表示
	@docker-compose logs -f backend

logs-frontend: ## フロントエンドログ表示
	@docker-compose logs -f frontend

logs-db: ## データベースログ表示
	@docker-compose logs -f database

logs-batch: ## バッチ処理ログ表示
	@docker-compose logs -f batch

# === Database Operations ===
db-shell: ## データベースシェルに接続
	@docker-compose exec database psql -U postgres -d job_matching_system

db-backup: ## データベースバックアップ
	@echo "Creating database backup..."
	@mkdir -p backups
	@docker-compose exec -T database pg_dump -U postgres job_matching_system > backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "Backup created in backups/ directory"

db-restore: ## データベース復元（backup.sqlファイルが必要）
	@if [ ! -f backup.sql ]; then echo "backup.sql file not found"; exit 1; fi
	@echo "Restoring database from backup.sql..."
	@docker-compose exec -T database psql -U postgres -d job_matching_system < backup.sql

db-migrate: ## データベースマイグレーション実行
	@docker-compose exec backend uv run alembic upgrade head

# === Batch Operations ===
batch-shell: ## バッチコンテナシェルに接続
	@docker-compose exec batch bash

batch-daily: ## 日次バッチ手動実行
	@echo "Running daily batch process..."
	@docker-compose exec batch /app/scripts/run_batch.sh daily_full

batch-incremental: ## 増分バッチ手動実行
	@echo "Running incremental batch process..."
	@docker-compose exec batch /app/scripts/run_batch.sh incremental_update

batch-maintenance: ## メンテナンスバッチ手動実行
	@echo "Running maintenance batch process..."
	@docker-compose exec batch /app/scripts/run_batch.sh maintenance

# === Health Checks ===
health: ## 全サービスのヘルスチェック
	@echo "Checking service health..."
	@echo "Frontend (3000): $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/api/health || echo 'FAIL')"
	@echo "Backend (8000): $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/health || echo 'FAIL')"
	@echo "Prometheus (9090): $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:9090/-/healthy || echo 'FAIL')"
	@echo "Grafana (3001): $$(curl -s -o /dev/null -w '%{http_code}' http://localhost:3001/api/health || echo 'FAIL')"
	@docker-compose exec database pg_isready -U postgres || echo "Database: FAIL"
	@docker-compose exec redis redis-cli ping || echo "Redis: FAIL"

status: ## サービス状態確認
	@docker-compose ps

# === Testing ===
test: ## 全テスト実行
	@echo "Running tests..."
	@docker-compose exec backend uv run pytest tests/ -v

test-backend: ## バックエンドテスト実行
	@docker-compose exec backend uv run pytest tests/ -v --cov=app

test-frontend: ## フロントエンドテスト実行
	@docker-compose exec frontend npm test

test-e2e: ## E2Eテスト実行
	@docker-compose exec frontend npm run test:e2e

# === Development Tools ===
shell-backend: ## バックエンドコンテナシェルに接続
	@docker-compose exec backend bash

shell-frontend: ## フロントエンドコンテナシェルに接続
	@docker-compose exec frontend sh

install-deps: ## 依存関係再インストール
	@docker-compose exec backend uv sync
	@docker-compose exec frontend npm install

lint: ## コード品質チェック
	@docker-compose exec backend uv run black . --check
	@docker-compose exec backend uv run flake8 .
	@docker-compose exec frontend npm run lint

format: ## コードフォーマット
	@docker-compose exec backend uv run black .
	@docker-compose exec frontend npm run format

# === Monitoring ===
monitor: ## 監視ダッシュボード表示
	@echo "Opening monitoring dashboards..."
	@echo "Prometheus: http://localhost:9090"
	@echo "Grafana: http://localhost:3001 (admin/admin)"
	@echo "Application: http://localhost:3000"

stats: ## Docker統計情報表示
	@docker stats

# === Cleanup ===
clean: ## 未使用のDockerリソースをクリーンアップ
	@echo "Cleaning up Docker resources..."
	@docker system prune -f
	@docker volume prune -f
	@docker network prune -f

clean-all: ## 全Dockerリソースをクリーンアップ（危険）
	@echo "WARNING: This will remove all Docker resources!"
	@read -p "Are you sure? (y/N): " confirm && [ "$$confirm" = "y" ]
	@docker system prune -a -f
	@docker volume prune -f

# === Production ===
deploy: ## 本番環境デプロイ
	@echo "Deploying to production..."
	@docker-compose -f docker-compose.yml -f docker-compose.prod.yml pull
	@docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps --build

scale-backend: ## バックエンドのスケールアウト
	@docker-compose up -d --scale backend=3

scale-batch: ## バッチ処理のスケールアウト
	@docker-compose up -d --scale batch=2

# === Backup & Restore ===
backup: ## 全データバックアップ
	@echo "Creating full system backup..."
	@mkdir -p backups
	@$(MAKE) db-backup
	@docker run --rm -v job-matching-system_postgres_data:/data -v $(PWD)/backups:/backup alpine tar czf /backup/postgres_data_$(shell date +%Y%m%d_%H%M%S).tar.gz -C /data .
	@docker run --rm -v job-matching-system_redis_data:/data -v $(PWD)/backups:/backup alpine tar czf /backup/redis_data_$(shell date +%Y%m%d_%H%M%S).tar.gz -C /data .
	@echo "Backup completed in backups/ directory"

# === Quick Actions ===
quick-start: setup build up ## クイックスタート（初回セットアップ〜起動）
	@echo "System started successfully!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend API: http://localhost:8000"
	@echo "Grafana: http://localhost:3001"

dev: up-dev logs ## 開発環境起動・ログ表示

reset: down-clean build up ## 完全リセット・再構築

# === Information ===
info: ## システム情報表示
	@echo "Job Matching System Information"
	@echo "================================"
	@echo "Docker Compose Version: $$(docker-compose --version)"
	@echo "Docker Version: $$(docker --version)"
	@echo ""
	@echo "Services:"
	@echo "  Frontend:   http://localhost:3000"
	@echo "  Backend:    http://localhost:8000"
	@echo "  Database:   localhost:5432"
	@echo "  Redis:      localhost:6379"
	@echo "  Prometheus: http://localhost:9090"
	@echo "  Grafana:    http://localhost:3001"
	@echo ""
	@echo "Data Directories:"
	@echo "  Logs:       ./logs/"
	@echo "  Data:       ./data/"
	@echo "  Backups:    ./backups/"