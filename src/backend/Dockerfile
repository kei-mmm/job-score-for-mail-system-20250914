# Backend Dockerfile for Job Matching System
FROM python:3.11-slim AS base

# システム依存関係インストール
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 作業ディレクトリ設定
WORKDIR /app

# Pythonの設定
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# === Development Stage ===
FROM base AS development

# 依存関係ファイルをコピー
COPY requirements.txt requirements-test.txt ./

# 開発依存関係も含めてインストール
RUN pip install --no-cache-dir -r requirements-test.txt

# アプリケーションコードをコピー
COPY . .

# 開発サーバー起動
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# === Production Stage ===
FROM base AS production

# 依存関係ファイルをコピー
COPY requirements.txt ./

# 本番依存関係のみインストール
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードをコピー
COPY . .

# ログディレクトリ作成
RUN mkdir -p /app/logs && \
    chmod 755 /app/logs

# 非rootユーザー作成
RUN groupadd -r appuser && useradd -r -g appuser appuser && \
    chown -R appuser:appuser /app
USER appuser

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ポート公開
EXPOSE 8000

# アプリケーション起動
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]