#!/bin/bash
# バッチ処理実行スクリプト
# Job Matching System Batch Execution Script

set -euo pipefail

# 環境変数設定
export PYTHONPATH=/app
export BATCH_MODE=true

# ログ設定
LOG_DIR="/app/logs"
BATCH_TYPE=${1:-"daily_full"}
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="${LOG_DIR}/batch_${BATCH_TYPE}_${TIMESTAMP}.log"

# ログディレクトリ確認
mkdir -p "$LOG_DIR"

# ログ開始
echo "=== バッチ処理開始: ${BATCH_TYPE} at $(date) ===" | tee -a "$LOG_FILE"

# バッチタイプに応じた処理実行
case "$BATCH_TYPE" in
    "daily_full")
        echo "日次フルバッチ処理を開始します..." | tee -a "$LOG_FILE"
        uv run python -m app.batch.daily_batch 2>&1 | tee -a "$LOG_FILE"
        ;;

    "incremental_update")
        echo "増分更新処理を開始します..." | tee -a "$LOG_FILE"
        uv run python -m app.batch.incremental_processor 2>&1 | tee -a "$LOG_FILE"
        ;;

    "maintenance")
        echo "システムメンテナンス処理を開始します..." | tee -a "$LOG_FILE"
        uv run python -m app.batch.maintenance 2>&1 | tee -a "$LOG_FILE"
        ;;

    "log_rotation")
        echo "ログローテーション処理を開始します..." | tee -a "$LOG_FILE"
        # ログローテーション実行
        find "$LOG_DIR" -name "*.log" -type f -mtime +7 -exec gzip {} \;
        find "$LOG_DIR" -name "*.log.gz" -type f -mtime +30 -delete
        echo "ログローテーション完了" | tee -a "$LOG_FILE"
        ;;

    "data_cleanup")
        echo "データクリーンアップ処理を開始します..." | tee -a "$LOG_FILE"
        uv run python -m app.batch.data_cleanup 2>&1 | tee -a "$LOG_FILE"
        ;;

    *)
        echo "エラー: 不明なバッチタイプ '$BATCH_TYPE'" | tee -a "$LOG_FILE"
        echo "利用可能なタイプ: daily_full, incremental_update, maintenance, log_rotation, data_cleanup" | tee -a "$LOG_FILE"
        exit 1
        ;;
esac

# 実行結果確認
if [ $? -eq 0 ]; then
    echo "=== バッチ処理成功: ${BATCH_TYPE} at $(date) ===" | tee -a "$LOG_FILE"
    exit 0
else
    echo "=== バッチ処理失敗: ${BATCH_TYPE} at $(date) ===" | tee -a "$LOG_FILE"
    exit 1
fi