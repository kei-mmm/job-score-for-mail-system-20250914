#!/bin/bash
set -e

# データベース初期化スクリプト
echo "Initializing Job Matching System Database..."

# データベース接続確認
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- データベース接続テスト
    SELECT version();

    -- 拡張機能の有効化
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    CREATE EXTENSION IF NOT EXISTS "pg_trgm";
    CREATE EXTENSION IF NOT EXISTS "btree_gin";
    CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

    -- タイムゾーン設定
    SET timezone = 'Asia/Tokyo';

    -- 基本的なロール作成
    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'app_user') THEN
            CREATE ROLE app_user WITH LOGIN PASSWORD 'app_password';
        END IF;

        IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'readonly_user') THEN
            CREATE ROLE readonly_user WITH LOGIN PASSWORD 'readonly_password';
        END IF;
    END
    \$\$;

    -- 権限設定
    GRANT CONNECT ON DATABASE $POSTGRES_DB TO app_user;
    GRANT CONNECT ON DATABASE $POSTGRES_DB TO readonly_user;

    GRANT USAGE ON SCHEMA public TO app_user;
    GRANT USAGE ON SCHEMA public TO readonly_user;

    GRANT CREATE ON SCHEMA public TO app_user;
    GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;

    -- デフォルト権限設定
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO readonly_user;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO app_user;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO app_user;
EOSQL

echo "Database initialization completed successfully!"

# マイグレーションファイルが存在する場合は実行
if [ -d "/docker-entrypoint-initdb.d/migrations" ]; then
    echo "Running database migrations..."
    for migration in /docker-entrypoint-initdb.d/migrations/*.sql; do
        if [ -f "$migration" ]; then
            echo "Executing migration: $(basename $migration)"
            psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f "$migration"
        fi
    done
fi

# シードデータが存在する場合は実行
if [ -d "/docker-entrypoint-initdb.d/seeds" ]; then
    echo "Loading seed data..."
    for seed in /docker-entrypoint-initdb.d/seeds/*.sql; do
        if [ -f "$seed" ]; then
            echo "Executing seed: $(basename $seed)"
            psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -f "$seed"
        fi
    done
fi

echo "Database setup completed!"