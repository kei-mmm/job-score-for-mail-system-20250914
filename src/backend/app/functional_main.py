"""
関数型求人マッチングシステム - メインエントリーポイント
Black/PEP8準拠の関数型アーキテクチャによる実装

実行例:
    python functional_main.py --mode daily_batch
    python functional_main.py --mode scoring --job-ids 1,2,3
    python functional_main.py --mode test
"""

import argparse
import logging
import sys
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.batch.functional_processors import execute_daily_batch, execute_single_phase
from app.services.scoring.functional_basic_score import calculate_basic_scores
from app.services.scoring.functional_seo_score import calculate_seo_scores

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("functional_app.log"),
    ],
)

logger = logging.getLogger(__name__)


def create_database_session(database_url: str):
    """
    データベースセッション作成

    Args:
        database_url: データベースURL

    Returns:
        SQLAlchemyセッション
    """
    engine = create_engine(database_url, echo=False)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def run_daily_batch(db_session, config: Optional[Dict] = None) -> bool:
    """
    日次バッチ実行

    Args:
        db_session: データベースセッション
        config: 設定

    Returns:
        実行成功フラグ
    """
    logger.info("=== 日次バッチ処理開始 ===")

    result = execute_daily_batch(db_session, config=config)

    if result.is_success():
        res = result.value
        logger.info(
            f"日次バッチ処理完了: "
            f"処理数={res.processed_count}, "
            f"エラー数={res.error_count}, "
            f"実行時間={res.processing_time:.2f}秒"
        )
        return True
    else:
        logger.error(f"日次バッチ処理失敗: {result.error}")
        return False


def run_scoring_test(db_session, job_ids: Optional[List[int]] = None) -> bool:
    """
    スコア計算テスト実行

    Args:
        db_session: データベースセッション
        job_ids: テスト対象求人IDリスト

    Returns:
        実行成功フラグ
    """
    logger.info("=== スコア計算テスト開始 ===")

    # テスト用求人ID（指定がない場合）
    if job_ids is None:
        job_ids = list(range(1, 101))  # 1-100

    try:
        # 基礎スコア計算
        logger.info("基礎スコア計算開始")
        basic_scores = calculate_basic_scores(db_session, job_ids)
        logger.info(f"基礎スコア計算完了: {len(basic_scores)}件")

        # SEOスコア計算
        logger.info("SEOスコア計算開始")
        seo_scores = calculate_seo_scores(db_session, job_ids)
        logger.info(f"SEOスコア計算完了: {len(seo_scores)}件")

        # 結果レポート
        logger.info("=== スコア計算結果レポート ===")
        logger.info(f"基礎スコア対象: {len(basic_scores)}件")
        logger.info(f"SEOスコア対象: {len(seo_scores)}件")

        if basic_scores:
            avg_basic = sum(basic_scores.values()) / len(basic_scores)
            max_basic = max(basic_scores.values())
            min_basic = min(basic_scores.values())
            logger.info(
                f"基礎スコア - 平均: {avg_basic:.2f}, 最大: {max_basic:.2f}, 最小: {min_basic:.2f}"
            )

        if seo_scores:
            avg_seo = sum(seo_scores.values()) / len(seo_scores)
            max_seo = max(seo_scores.values())
            min_seo = min(seo_scores.values())
            logger.info(
                f"SEOスコア - 平均: {avg_seo:.2f}, 最大: {max_seo:.2f}, 最小: {min_seo:.2f}"
            )

        return True

    except Exception as e:
        logger.error(f"スコア計算テスト失敗: {e}")
        return False


def run_single_phase_test(db_session, phase_name: str) -> bool:
    """
    単一フェーズテスト実行

    Args:
        db_session: データベースセッション
        phase_name: フェーズ名

    Returns:
        実行成功フラグ
    """
    logger.info(f"=== {phase_name}フェーズテスト開始 ===")

    result = execute_single_phase(db_session, phase_name)

    if result.is_success():
        res = result.value
        logger.info(
            f"{phase_name}フェーズテスト完了: "
            f"処理数={res.processed_count}, "
            f"エラー数={res.error_count}, "
            f"実行時間={res.processing_time:.2f}秒"
        )
        return True
    else:
        logger.error(f"{phase_name}フェーズテスト失敗: {result.error}")
        return False


def run_functional_tests(db_session) -> bool:
    """
    関数型実装の統合テスト実行

    Args:
        db_session: データベースセッション

    Returns:
        実行成功フラグ
    """
    logger.info("=== 関数型実装 統合テスト開始 ===")

    test_results = []

    # 1. スコア計算テスト
    logger.info("1. スコア計算テスト")
    test_results.append(run_scoring_test(db_session, [1, 2, 3, 4, 5]))

    # 2. 各フェーズテスト
    phases = ["job_import", "scoring", "profile_update", "matching", "email_delivery"]

    for i, phase in enumerate(phases, 2):
        logger.info(f"{i}. {phase}フェーズテスト")
        test_results.append(run_single_phase_test(db_session, phase))

    # 結果まとめ
    success_count = sum(test_results)
    total_count = len(test_results)

    logger.info(f"=== 統合テスト結果: {success_count}/{total_count} 成功 ===")

    if success_count == total_count:
        logger.info("全てのテストが成功しました！")
        return True
    else:
        logger.error(f"{total_count - success_count}個のテストが失敗しました。")
        return False


def parse_job_ids(job_ids_str: str) -> List[int]:
    """
    求人ID文字列をパース

    Args:
        job_ids_str: カンマ区切り求人ID文字列

    Returns:
        求人IDリスト
    """
    try:
        return [int(id_str.strip()) for id_str in job_ids_str.split(",")]
    except ValueError as e:
        logger.error(f"求人ID文字列パースエラー: {e}")
        return []


def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(
        description="関数型求人マッチングシステム",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
実行例:
  %(prog)s --mode daily_batch                    # 日次バッチ実行
  %(prog)s --mode scoring --job-ids 1,2,3       # スコア計算テスト
  %(prog)s --mode phase --phase-name matching   # 単一フェーズテスト
  %(prog)s --mode test                           # 統合テスト実行
        """,
    )

    parser.add_argument(
        "--mode",
        choices=["daily_batch", "scoring", "phase", "test"],
        required=True,
        help="実行モード",
    )

    parser.add_argument(
        "--database-url",
        default="postgresql://localhost/jobmatching",
        help="データベースURL",
    )

    parser.add_argument(
        "--job-ids", type=str, help="テスト対象求人ID（カンマ区切り）"
    )

    parser.add_argument(
        "--phase-name",
        choices=["job_import", "scoring", "profile_update", "matching", "email_delivery"],
        help="単一フェーズ名",
    )

    parser.add_argument(
        "--config-file", type=str, help="設定ファイルパス"
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="ログレベル",
    )

    args = parser.parse_args()

    # ログレベル設定
    logging.getLogger().setLevel(getattr(logging, args.log_level))

    logger.info(f"関数型求人マッチングシステム開始 - モード: {args.mode}")
    logger.info(f"実行時刻: {datetime.now().isoformat()}")

    try:
        # データベースセッション作成
        db_session = create_database_session(args.database_url)

        # 設定読み込み
        config = {}
        if args.config_file:
            # 設定ファイル読み込み実装
            pass

        # モード別実行
        success = False

        if args.mode == "daily_batch":
            success = run_daily_batch(db_session, config)

        elif args.mode == "scoring":
            job_ids = None
            if args.job_ids:
                job_ids = parse_job_ids(args.job_ids)

            success = run_scoring_test(db_session, job_ids)

        elif args.mode == "phase":
            if not args.phase_name:
                logger.error("--phase-name の指定が必要です")
                sys.exit(1)

            success = run_single_phase_test(db_session, args.phase_name)

        elif args.mode == "test":
            success = run_functional_tests(db_session)

        # 結果出力
        if success:
            logger.info("処理が正常に完了しました")
            sys.exit(0)
        else:
            logger.error("処理が失敗しました")
            sys.exit(1)

    except Exception as e:
        logger.error(f"予期しないエラーが発生しました: {e}")
        sys.exit(1)

    finally:
        # セッションクリーンアップ
        try:
            db_session.close()
        except:
            pass


if __name__ == "__main__":
    main()