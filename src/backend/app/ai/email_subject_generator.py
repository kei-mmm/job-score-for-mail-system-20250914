"""
GPT-4o-mini メール件名生成AI
パーソナライズされた魅力的なメール件名の自動生成
"""

import logging
import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import openai
from openai import AsyncOpenAI
import json

logger = logging.getLogger(__name__)


class EmailSubjectGenerator:
    """GPT-4o-mini を使用したメール件名生成クラス"""

    def __init__(self, api_key: str):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"

        # システムプロンプト
        self.system_prompt = """あなたは求人情報メールの件名作成専門家です。
開封率の高い、魅力的で具体的な件名を生成してください。

件名作成ルール:
- 最大50文字以内
- 絵文字は使用しない
- 地域や職種などの具体的な情報を含める
- 緊急性や特別感を演出
- 親しみやすく、スパムっぽくない表現
- 日本語の自然な表現を使用

出力形式:
1つの件名のみを出力してください。説明や装飾は不要です。"""

        # 生成統計
        self.stats = {
            "total_requests": 0,
            "successful_generations": 0,
            "failed_generations": 0,
            "avg_response_time": 0.0
        }

    async def generate_single_subject(
        self,
        user_data: Dict,
        job_data: List[Dict],
        email_context: Dict
    ) -> Optional[str]:
        """
        単一メール件名生成

        Args:
            user_data: ユーザー情報
            job_data: 推薦求人データ
            email_context: メール配信コンテキスト

        Returns:
            生成された件名（失敗時はNone）
        """
        try:
            start_time = datetime.now()
            self.stats["total_requests"] += 1

            # ユーザープロンプト作成
            user_prompt = self._create_user_prompt(user_data, job_data, email_context)

            # GPT-4o-mini API呼び出し
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=100,
                temperature=0.7,
                top_p=0.9,
                frequency_penalty=0.3,
                presence_penalty=0.2
            )

            subject = response.choices[0].message.content.strip()

            # 文字数制限チェック
            if len(subject) > 50:
                subject = subject[:47] + "..."

            # 統計更新
            response_time = (datetime.now() - start_time).total_seconds()
            self._update_stats(response_time, True)

            logger.debug(f"AI件名生成成功: {subject}")
            return subject

        except Exception as e:
            logger.error(f"AI件名生成エラー: {e}")
            self._update_stats(0, False)
            return None

    async def generate_batch_subjects(
        self,
        email_requests: List[Dict]
    ) -> List[Optional[str]]:
        """
        バッチ件名生成

        Args:
            email_requests: メール送信要求リスト

        Returns:
            生成された件名リスト
        """
        try:
            # 同時実行数制限（API制限対応）
            semaphore = asyncio.Semaphore(10)  # 最大10件同時実行

            async def generate_with_limit(request):
                async with semaphore:
                    return await self.generate_single_subject(
                        request["user_data"],
                        request["job_data"],
                        request["email_context"]
                    )

            # バッチ実行
            tasks = [generate_with_limit(req) for req in email_requests]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # エラーハンドリング
            subjects = []
            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"バッチ件名生成エラー: {result}")
                    subjects.append(None)
                else:
                    subjects.append(result)

            logger.info(f"バッチ件名生成完了: {len(subjects)}件中{sum(1 for s in subjects if s)}件成功")
            return subjects

        except Exception as e:
            logger.error(f"バッチ件名生成エラー: {e}")
            return [None] * len(email_requests)

    def _create_user_prompt(
        self,
        user_data: Dict,
        job_data: List[Dict],
        email_context: Dict
    ) -> str:
        """ユーザー向けプロンプト作成"""

        # ユーザー情報
        location = user_data.get("location", "関東エリア")
        user_type = user_data.get("type", "一般")

        # 求人情報（上位3件）
        top_jobs = job_data[:3]
        job_titles = [job.get("application_name", "") for job in top_jobs if job.get("application_name")]

        # 特別な特徴抽出
        special_features = []
        for job in top_jobs:
            if job.get("high_salary"):
                special_features.append("高時給")
            if job.get("daily_payment"):
                special_features.append("日払いOK")
            if job.get("inexperience_ok"):
                special_features.append("未経験歓迎")
            if job.get("immediate_start"):
                special_features.append("即日勤務可")

        # 配信コンテキスト
        total_jobs = email_context.get("total_jobs", 40)
        delivery_time = email_context.get("delivery_time", "morning")

        prompt = f"""
以下の情報から、求人メールの開封率の高い件名を生成してください：

【対象ユーザー】
居住地: {location}
ユーザータイプ: {user_type}

【今回の推薦求人情報】
・総求人数: {total_jobs}件
・主な求人:
{chr(10).join([f"  - {title}" for title in job_titles[:3]])}

【特別な特徴】
{', '.join(special_features[:3]) if special_features else 'なし'}

【配信タイミング】
{delivery_time}配信

【要求事項】
・地域を活かした親しみやすさ
・具体的な職種や特徴を含める
・今すぐ見たくなる魅力的な表現
・50文字以内、絵文字なし
・スパムっぽくない自然な日本語

件名を1つ生成してください：
        """

        return prompt.strip()

    def _update_stats(self, response_time: float, success: bool):
        """統計更新"""
        if success:
            self.stats["successful_generations"] += 1
        else:
            self.stats["failed_generations"] += 1

        # 平均応答時間計算
        total_successful = self.stats["successful_generations"]
        if total_successful > 0:
            current_avg = self.stats["avg_response_time"]
            self.stats["avg_response_time"] = (
                (current_avg * (total_successful - 1) + response_time) / total_successful
            )

    def get_fallback_subject(
        self,
        user_data: Dict,
        job_data: List[Dict],
        email_context: Dict
    ) -> str:
        """
        AI生成失敗時のフォールバック件名

        Args:
            user_data: ユーザー情報
            job_data: 推薦求人データ
            email_context: メール配信コンテキスト

        Returns:
            フォールバック件名
        """
        try:
            location = user_data.get("location", "あなたのエリア")
            job_count = email_context.get("total_jobs", 40)

            # テンプレートベース件名生成
            templates = [
                f"【{location}限定】今週のおすすめ求人{job_count}件をお届け",
                f"{location}エリアの注目求人情報（{job_count}件）",
                f"【求人速報】{location}の人気バイト情報を厳選してお届け",
                f"{location}周辺の最新求人情報{job_count}件",
                f"今すぐ応募！{location}のおすすめバイト特集"
            ]

            # ユーザーIDベースのハッシュ選択（一貫性確保）
            import hashlib
            user_id = str(user_data.get("user_id", "default"))
            hash_val = int(hashlib.md5(user_id.encode()).hexdigest(), 16)
            selected = templates[hash_val % len(templates)]

            return selected

        except Exception as e:
            logger.error(f"フォールバック件名生成エラー: {e}")
            return "今週のおすすめ求人情報"

    def get_generation_stats(self) -> Dict:
        """生成統計取得"""
        success_rate = 0.0
        if self.stats["total_requests"] > 0:
            success_rate = (
                self.stats["successful_generations"] /
                self.stats["total_requests"] * 100
            )

        return {
            **self.stats,
            "success_rate_percent": round(success_rate, 2)
        }

    async def test_connection(self) -> bool:
        """API接続テスト"""
        try:
            test_response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "テスト用システムメッセージ"},
                    {"role": "user", "content": "「テスト」と回答してください。"}
                ],
                max_tokens=10,
                temperature=0
            )

            response_text = test_response.choices[0].message.content.strip()
            return "テスト" in response_text

        except Exception as e:
            logger.error(f"API接続テストエラー: {e}")
            return False

    def clear_stats(self):
        """統計リセット"""
        self.stats = {
            "total_requests": 0,
            "successful_generations": 0,
            "failed_generations": 0,
            "avg_response_time": 0.0
        }


# ファクトリー関数
def create_email_subject_generator(api_key: str) -> EmailSubjectGenerator:
    """EmailSubjectGenerator インスタンス作成"""
    if not api_key:
        raise ValueError("OpenAI API キーが必要です")

    return EmailSubjectGenerator(api_key)


# 使用例
async def example_usage():
    """使用例"""
    generator = create_email_subject_generator("your-openai-api-key")

    # 接続テスト
    if not await generator.test_connection():
        print("API接続失敗")
        return

    # 単一件名生成
    user_data = {
        "user_id": "user123",
        "location": "東京都渋谷区",
        "type": "アクティブユーザー"
    }

    job_data = [
        {
            "application_name": "カフェスタッフ",
            "company_name": "スターバックス",
            "high_salary": True
        },
        {
            "application_name": "コンビニ店員",
            "company_name": "セブンイレブン",
            "daily_payment": True
        }
    ]

    email_context = {
        "total_jobs": 25,
        "delivery_time": "morning"
    }

    subject = await generator.generate_single_subject(
        user_data, job_data, email_context
    )

    print(f"生成された件名: {subject}")
    print(f"統計: {generator.get_generation_stats()}")


if __name__ == "__main__":
    asyncio.run(example_usage())