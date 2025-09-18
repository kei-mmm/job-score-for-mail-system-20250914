# Frontend Dockerfile for Job Matching System
FROM node:18-alpine AS base

# 作業ディレクトリ設定
WORKDIR /app

# package.jsonとpackage-lock.jsonをコピー
COPY package*.json ./

# === Development Stage ===
FROM base AS development

# 開発依存関係を含む全ての依存関係をインストール
RUN npm ci && npm cache clean --force

# アプリケーションコードをコピー
COPY . .

# ポート公開
EXPOSE 3000

# 環境変数設定
ENV NODE_ENV=development

# 開発サーバー起動
CMD ["npm", "run", "dev"]

# === Production Stage ===
FROM base AS production

# 本番依存関係のみインストール
RUN npm ci --only=production && npm cache clean --force

# アプリケーションコードをコピー
COPY . .

# Next.jsのビルド
RUN npm run build

# 非rootユーザー作成
RUN addgroup -g 1001 -S nodejs && \
    adduser -S nextjs -u 1001

# 所有者変更
RUN chown -R nextjs:nodejs /app
USER nextjs

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:3000/api/health || exit 1

# ポート公開
EXPOSE 3000

# 環境変数設定
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# アプリケーション起動
CMD ["npm", "start"]