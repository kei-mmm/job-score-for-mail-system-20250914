#!/usr/bin/env python3
"""
簡単な非同期処理テスト
"""

import asyncio
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.async_manager import AsyncDatabaseManager


async def test_simple_db():
    """簡単なデータベーステスト"""
    print("=== 簡単な非同期データベーステスト ===")

    db_manager = AsyncDatabaseManager("sqlite+aiosqlite:///./test_simple.db")

    try:
        # テーブル作成
        await db_manager.execute_query("""
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY,
                name TEXT
            )
        """)
        print("✅ テーブル作成成功")

        # データ挿入
        await db_manager.execute_query(
            "INSERT INTO test_table (name) VALUES (:name)",
            {"name": "Test Item"}
        )
        print("✅ データ挿入成功")

        # データ取得
        result = await db_manager.execute_query("SELECT COUNT(*) FROM test_table")
        print(f"結果: {result}")
        print(f"結果型: {type(result)}")

        if result:
            print(f"最初の行: {result[0]}")
            print(f"最初の行の型: {type(result[0])}")

        # クリーンアップ
        await db_manager.execute_query("DROP TABLE test_table")
        await db_manager.close()

    except Exception as e:
        print(f"エラー: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_simple_db())