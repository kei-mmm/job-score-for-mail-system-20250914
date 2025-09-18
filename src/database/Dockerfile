# Database Dockerfile for Job Matching System
FROM postgres:15-alpine

# 環境変数設定
ENV POSTGRES_DB=job_matching_system
ENV POSTGRES_USER=postgres
ENV POSTGRES_PASSWORD=postgres
ENV PGDATA=/var/lib/postgresql/data/pgdata

# タイムゾーン設定
ENV TZ=Asia/Tokyo
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# PostgreSQL設定の最適化
COPY postgresql.conf /etc/postgresql/postgresql.conf
COPY pg_hba.conf /etc/postgresql/pg_hba.conf

# 初期化スクリプトディレクトリ作成
RUN mkdir -p /docker-entrypoint-initdb.d

# データベース初期化スクリプト
COPY migrations/ /docker-entrypoint-initdb.d/migrations/
COPY seeds/ /docker-entrypoint-initdb.d/seeds/
COPY init-db.sh /docker-entrypoint-initdb.d/

# スクリプトに実行権限付与
RUN chmod +x /docker-entrypoint-initdb.d/init-db.sh

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD pg_isready -U $POSTGRES_USER -d $POSTGRES_DB || exit 1

# データ永続化ボリューム
VOLUME ["/var/lib/postgresql/data"]

# ポート公開
EXPOSE 5432

# PostgreSQL起動
CMD ["postgres", "-c", "config_file=/etc/postgresql/postgresql.conf"]