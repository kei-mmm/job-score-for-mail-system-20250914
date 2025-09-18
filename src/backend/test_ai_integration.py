"""
AI連携機能詳細テスト
GPT-4o-mini統合、件名生成品質、トークン最適化、フォールバック機能
"""

import pytest
import asyncio
import json
import re
from typing import Dict, List, Optional, Any
from unittest.mock import AsyncMock, Mock, patch
from dataclasses import dataclass
from datetime import datetime
import hashlib


# テスト用AI統合モック
@dataclass
class AIResponse:
    success: bool
    content: Optional[str] = None
    error_message: Optional[str] = None
    tokens_used: int = 0
    response_time_ms: int = 0
    model_used: str = "gpt-4o-mini"


@dataclass
class SubjectQualityMetrics:
    character_count: int
    contains_location: bool
    contains_job_type: bool
    contains_urgency: bool
    spam_score: float  # 0-1, 0が最良
    readability_score: float  # 0-1, 1が最良
    personalization_score: float  # 0-1, 1が最良


class MockGPTEmailGenerator:
    """GPT-4o-mini メール件名生成モック（高品質）"""

    def __init__(self, api_key: str = "test_key"):
        self.api_key = api_key
        self.model = "gpt-4o-mini"
        self.stats = {
            "total_requests": 0,
            "successful_generations": 0,
            "failed_generations": 0,
            "total_tokens_used": 0,
            "avg_response_time": 0.0
        }
        self.request_history = []

        # 失敗率制御（テスト用）
        self.failure_rate = 0.05  # 5%
        self.rate_limit_remaining = 1000

    async def generate_email_subject(
        self,
        user_data: Dict,
        job_data: List[Dict],
        email_context: Dict
    ) -> AIResponse:
        """メール件名生成（品質重視）"""
        start_time = datetime.now()
        self.stats["total_requests"] += 1

        # リクエスト履歴記録
        request_record = {
            "timestamp": start_time,
            "user_id": user_data.get("user_id"),
            "location": user_data.get("location"),
            "job_count": len(job_data),
            "email_context": email_context
        }
        self.request_history.append(request_record)

        # APIレート制限シミュレーション
        if self.rate_limit_remaining <= 0:
            self.stats["failed_generations"] += 1
            return AIResponse(
                success=False,
                error_message="Rate limit exceeded",
                response_time_ms=2000
            )

        self.rate_limit_remaining -= 1

        # 処理時間シミュレーション
        await asyncio.sleep(0.1)  # 100ms

        # 失敗率シミュレーション
        import random
        if random.random() < self.failure_rate:
            self.stats["failed_generations"] += 1
            return AIResponse(
                success=False,
                error_message="API server error",
                response_time_ms=1500
            )

        # 件名生成ロジック（品質重視）
        location = user_data.get("location", "全国")
        user_type = user_data.get("type", "一般")
        job_count = len(job_data)

        # トップ求人情報取得
        top_job = job_data[0] if job_data else {}
        job_title = top_job.get("application_name", "求人")
        company_name = top_job.get("company_name", "")

        # 特別特徴抽出
        special_features = []
        high_salary_jobs = sum(1 for job in job_data if job.get("salary", 0) >= 2000)
        if high_salary_jobs > 0:
            special_features.append("高時給")

        daily_payment_jobs = sum(1 for job in job_data if job.get("daily_payment", False))
        if daily_payment_jobs > 0:
            special_features.append("日払いOK")

        inexperience_ok_jobs = sum(1 for job in job_data if job.get("inexperience_ok", False))
        if inexperience_ok_jobs > 0:
            special_features.append("未経験歓迎")

        # 配信タイミング考慮
        delivery_time = email_context.get("delivery_time", "morning")
        time_prefix = {
            "morning": "今日の",
            "afternoon": "午後の",
            "evening": "夜の"
        }.get(delivery_time, "")

        # パーソナライゼーション
        personalization_elements = []
        if user_type == "active":
            personalization_elements.append("あなたにぴったりの")
        elif user_type == "returning":
            personalization_elements.append("おかえりなさい！")

        # 件名テンプレート生成（複数パターン）
        templates = [
            f"【{location}限定】{time_prefix}{job_title}など{job_count}件の新着求人",
            f"{location}エリア｜{job_title}他{job_count-1}件のおすすめ求人",
            f"【{', '.join(special_features[:2])}】{location}の{job_title}等{job_count}件",
            f"{time_prefix}チェック！{location}で{job_title}含む{job_count}件の求人",
            f"【急募多数】{location}｜{job_title}など注目の{job_count}件"
        ]

        if special_features:
            templates.extend([
                f"【{special_features[0]}】{location}の{job_title}他{job_count-1}件",
                f"{location}限定｜{special_features[0]}{job_title}等{job_count}件の求人"
            ])

        # ユーザー固有の選択（一貫性確保）
        user_hash = hashlib.md5(str(user_data.get("user_id", "default")).encode()).hexdigest()
        template_index = int(user_hash, 16) % len(templates)
        selected_subject = templates[template_index]

        # 文字数制限（50文字以内）
        if len(selected_subject) > 50:
            selected_subject = selected_subject[:47] + "..."

        # トークン使用量計算
        prompt_length = len(str(user_data)) + len(str(job_data)) + len(str(email_context))
        estimated_tokens = prompt_length // 4 + 20  # GPTトークン推定
        self.stats["total_tokens_used"] += estimated_tokens

        # 統計更新
        end_time = datetime.now()
        response_time = (end_time - start_time).total_seconds() * 1000
        self.stats["successful_generations"] += 1
        self._update_avg_response_time(response_time)

        return AIResponse(
            success=True,
            content=selected_subject,
            tokens_used=estimated_tokens,
            response_time_ms=int(response_time),
            model_used=self.model
        )

    def _update_avg_response_time(self, response_time: float):
        """平均応答時間更新"""
        total_success = self.stats["successful_generations"]
        if total_success > 1:
            current_avg = self.stats["avg_response_time"]
            self.stats["avg_response_time"] = (
                (current_avg * (total_success - 1) + response_time) / total_success
            )
        else:
            self.stats["avg_response_time"] = response_time

    def get_fallback_subject(
        self,
        user_data: Dict,
        job_data: List[Dict],
        email_context: Dict
    ) -> str:
        """フォールバック件名生成（AI失敗時）"""
        location = user_data.get("location", "あなたのエリア")
        job_count = len(job_data)

        fallback_templates = [
            f"【{location}限定】今週のおすすめ求人{job_count}件をお届け",
            f"{location}エリアの注目求人情報（{job_count}件）",
            f"【求人速報】{location}の人気バイト情報を厳選してお届け",
            f"{location}周辺の最新求人情報{job_count}件",
            f"今すぐ応募！{location}のおすすめバイト特集"
        ]

        # ユーザーIDベースの一貫選択
        user_id = str(user_data.get("user_id", "default"))
        hash_val = int(hashlib.md5(user_id.encode()).hexdigest(), 16)
        return fallback_templates[hash_val % len(fallback_templates)]

    async def batch_generate_subjects(
        self,
        requests: List[Dict]
    ) -> List[AIResponse]:
        """一括件名生成（効率化）"""
        # 並行実行制限（API制限対応）
        semaphore = asyncio.Semaphore(10)

        async def generate_with_limit(request):
            async with semaphore:
                return await self.generate_email_subject(
                    request["user_data"],
                    request["job_data"],
                    request["email_context"]
                )

        tasks = [generate_with_limit(req) for req in requests]
        return await asyncio.gather(*tasks, return_exceptions=True)

    def analyze_generation_quality(self, subjects: List[str]) -> Dict[str, Any]:
        """生成品質分析"""
        if not subjects:
            return {"error": "No subjects to analyze"}

        quality_metrics = []
        for subject in subjects:
            metrics = self._analyze_subject_quality(subject)
            quality_metrics.append(metrics)

        # 統計計算
        avg_length = sum(m.character_count for m in quality_metrics) / len(quality_metrics)
        location_coverage = sum(1 for m in quality_metrics if m.contains_location) / len(quality_metrics)
        job_type_coverage = sum(1 for m in quality_metrics if m.contains_job_type) / len(quality_metrics)
        urgency_coverage = sum(1 for m in quality_metrics if m.contains_urgency) / len(quality_metrics)
        avg_spam_score = sum(m.spam_score for m in quality_metrics) / len(quality_metrics)
        avg_readability = sum(m.readability_score for m in quality_metrics) / len(quality_metrics)
        avg_personalization = sum(m.personalization_score for m in quality_metrics) / len(quality_metrics)

        return {
            "total_subjects": len(subjects),
            "average_length": round(avg_length, 1),
            "location_coverage_rate": round(location_coverage * 100, 1),
            "job_type_coverage_rate": round(job_type_coverage * 100, 1),
            "urgency_coverage_rate": round(urgency_coverage * 100, 1),
            "average_spam_score": round(avg_spam_score, 3),
            "average_readability_score": round(avg_readability, 3),
            "average_personalization_score": round(avg_personalization, 3),
            "quality_grade": self._calculate_overall_grade(quality_metrics)
        }

    def _analyze_subject_quality(self, subject: str) -> SubjectQualityMetrics:
        """個別件名品質分析"""
        char_count = len(subject)

        # 地域情報確認
        location_keywords = ["東京", "大阪", "名古屋", "福岡", "札幌", "仙台", "広島", "エリア", "限定", "周辺"]
        contains_location = any(keyword in subject for keyword in location_keywords)

        # 職種情報確認
        job_keywords = ["開発", "エンジニア", "デザイナー", "営業", "事務", "販売", "求人", "バイト"]
        contains_job_type = any(keyword in subject for keyword in job_keywords)

        # 緊急性確認
        urgency_keywords = ["急募", "今すぐ", "限定", "新着", "速報", "注目", "おすすめ"]
        contains_urgency = any(keyword in subject for keyword in urgency_keywords)

        # スパムスコア計算（0-1, 0が良い）
        spam_indicators = ["!!!", "絶対", "確実", "保証", "無料", "プレゼント"]
        spam_score = sum(1 for indicator in spam_indicators if indicator in subject) / len(spam_indicators)

        # 読みやすさスコア（0-1, 1が良い）
        readability_score = 1.0
        if char_count > 50:
            readability_score -= 0.3
        if char_count < 10:
            readability_score -= 0.5
        if subject.count("【") != subject.count("】"):
            readability_score -= 0.2

        # パーソナライゼーションスコア
        personalization_score = 0.0
        if contains_location:
            personalization_score += 0.4
        if contains_job_type:
            personalization_score += 0.3
        if contains_urgency:
            personalization_score += 0.3

        return SubjectQualityMetrics(
            character_count=char_count,
            contains_location=contains_location,
            contains_job_type=contains_job_type,
            contains_urgency=contains_urgency,
            spam_score=spam_score,
            readability_score=max(0.0, readability_score),
            personalization_score=min(1.0, personalization_score)
        )

    def _calculate_overall_grade(self, metrics: List[SubjectQualityMetrics]) -> str:
        """総合品質グレード計算"""
        if not metrics:
            return "N/A"

        total_score = 0
        for metric in metrics:
            score = (
                metric.readability_score * 0.4 +
                metric.personalization_score * 0.4 +
                (1 - metric.spam_score) * 0.2
            )
            total_score += score

        avg_score = total_score / len(metrics)

        if avg_score >= 0.9:
            return "A"
        elif avg_score >= 0.8:
            return "B"
        elif avg_score >= 0.7:
            return "C"
        elif avg_score >= 0.6:
            return "D"
        else:
            return "F"


# テストフィクスチャ
@pytest.fixture
def ai_generator():
    """AI件名生成器"""
    return MockGPTEmailGenerator()


@pytest.fixture
def sample_user_data():
    """サンプルユーザーデータ"""
    return {
        "user_id": 12345,
        "email": "test@example.com",
        "location": "東京都渋谷区",
        "type": "active",
        "preferences": ["IT", "リモートワーク"]
    }


@pytest.fixture
def sample_job_data():
    """サンプル求人データ"""
    return [
        {
            "application_name": "Python開発者",
            "company_name": "テックスタート株式会社",
            "salary": 2500,
            "daily_payment": True,
            "inexperience_ok": False
        },
        {
            "application_name": "Reactエンジニア",
            "company_name": "フロントエンド合同会社",
            "salary": 2200,
            "daily_payment": False,
            "inexperience_ok": True
        },
        {
            "application_name": "UI/UXデザイナー",
            "company_name": "デザインスタジオ",
            "salary": 2000,
            "daily_payment": True,
            "inexperience_ok": True
        }
    ]


@pytest.fixture
def sample_email_context():
    """サンプルメールコンテキスト"""
    return {
        "total_jobs": 25,
        "delivery_time": "morning",
        "campaign_type": "daily_recommendation",
        "user_segment": "active_job_seekers"
    }


# AI連携基本機能テスト
@pytest.mark.asyncio
async def test_ai_subject_generation_success(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """AI件名生成成功テスト"""
    response = await ai_generator.generate_email_subject(
        sample_user_data, sample_job_data, sample_email_context
    )

    assert response.success == True
    assert response.content is not None
    assert len(response.content) <= 50
    assert response.tokens_used > 0
    assert response.response_time_ms > 0
    assert ai_generator.stats["successful_generations"] == 1


@pytest.mark.asyncio
async def test_ai_subject_generation_failure_handling(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """AI件名生成失敗ハンドリングテスト"""
    # 失敗率を100%に設定
    ai_generator.failure_rate = 1.0

    response = await ai_generator.generate_email_subject(
        sample_user_data, sample_job_data, sample_email_context
    )

    assert response.success == False
    assert response.error_message is not None
    assert ai_generator.stats["failed_generations"] == 1


def test_fallback_subject_generation(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """フォールバック件名生成テスト"""
    fallback_subject = ai_generator.get_fallback_subject(
        sample_user_data, sample_job_data, sample_email_context
    )

    assert len(fallback_subject) > 0
    assert len(fallback_subject) <= 50
    assert "東京" in fallback_subject  # 位置情報が含まれる
    assert str(len(sample_job_data)) in fallback_subject  # 求人数が含まれる


# 件名品質テスト
@pytest.mark.asyncio
async def test_subject_quality_metrics(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """件名品質メトリクステスト"""
    # 複数件名生成
    subjects = []
    for i in range(10):
        user_data = {**sample_user_data, "user_id": sample_user_data["user_id"] + i}
        response = await ai_generator.generate_email_subject(
            user_data, sample_job_data, sample_email_context
        )
        if response.success:
            subjects.append(response.content)

    # 品質分析
    quality_analysis = ai_generator.analyze_generation_quality(subjects)

    assert quality_analysis["total_subjects"] > 0
    assert quality_analysis["average_length"] <= 50
    assert quality_analysis["location_coverage_rate"] >= 80  # 80%以上で地域情報含有
    assert quality_analysis["job_type_coverage_rate"] >= 70  # 70%以上で職種情報含有
    assert quality_analysis["average_spam_score"] <= 0.1  # スパムスコア10%以下
    assert quality_analysis["quality_grade"] in ["A", "B", "C", "D", "F"]


# パーソナライゼーションテスト
@pytest.mark.asyncio
async def test_personalization_consistency(ai_generator, sample_job_data, sample_email_context):
    """パーソナライゼーション一貫性テスト"""
    user_data_1 = {"user_id": 100, "location": "東京都", "type": "active"}
    user_data_2 = {"user_id": 200, "location": "大阪府", "type": "returning"}

    # 同じユーザーに対して複数回生成
    subjects_user1 = []
    subjects_user2 = []

    for _ in range(3):
        response1 = await ai_generator.generate_email_subject(user_data_1, sample_job_data, sample_email_context)
        response2 = await ai_generator.generate_email_subject(user_data_2, sample_job_data, sample_email_context)

        if response1.success:
            subjects_user1.append(response1.content)
        if response2.success:
            subjects_user2.append(response2.content)

    # 同じユーザーの件名は一貫している
    assert len(set(subjects_user1)) == 1, "同一ユーザーの件名は一貫しているべき"
    assert len(set(subjects_user2)) == 1, "同一ユーザーの件名は一貫しているべき"

    # 異なるユーザーの件名は異なる（位置情報の差）
    if subjects_user1 and subjects_user2:
        assert subjects_user1[0] != subjects_user2[0], "異なるユーザーの件名は異なるべき"
        assert "東京" in subjects_user1[0]
        assert "大阪" in subjects_user2[0]


# バッチ処理テスト
@pytest.mark.asyncio
async def test_batch_subject_generation(ai_generator, sample_email_context):
    """一括件名生成テスト"""
    # バッチリクエスト作成
    batch_requests = []
    for i in range(20):
        user_data = {
            "user_id": 1000 + i,
            "location": f"エリア{i % 5}",
            "type": "active"
        }
        job_data = [
            {"application_name": f"求人{i}", "company_name": f"会社{i}", "salary": 1500 + i * 50}
        ]
        batch_requests.append({
            "user_data": user_data,
            "job_data": job_data,
            "email_context": sample_email_context
        })

    # バッチ実行
    responses = await ai_generator.batch_generate_subjects(batch_requests)

    # 結果検証
    successful_responses = [r for r in responses if isinstance(r, AIResponse) and r.success]
    assert len(successful_responses) >= 18  # 90%以上成功

    # 生成された件名の多様性確認
    subjects = [r.content for r in successful_responses]
    unique_subjects = set(subjects)
    assert len(unique_subjects) >= len(subjects) * 0.8  # 80%以上がユニーク


# トークン効率テスト
@pytest.mark.asyncio
async def test_token_efficiency(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """トークン使用効率テスト"""
    # 異なるサイズのデータでテスト
    test_cases = [
        {"job_count": 1, "context_size": "small"},
        {"job_count": 5, "context_size": "medium"},
        {"job_count": 10, "context_size": "large"}
    ]

    token_efficiency = []

    for case in test_cases:
        job_data = sample_job_data[:case["job_count"]]
        response = await ai_generator.generate_email_subject(
            sample_user_data, job_data, sample_email_context
        )

        if response.success:
            efficiency = len(response.content) / response.tokens_used  # 文字/トークン比
            token_efficiency.append({
                "case": case["context_size"],
                "tokens_used": response.tokens_used,
                "characters_generated": len(response.content),
                "efficiency": efficiency
            })

    # 効率性確認（トークン使用量が正常であることを確認）
    assert len(token_efficiency) > 0, "少なくとも1つのテストケースは成功すべき"
    assert all(e["tokens_used"] > 0 for e in token_efficiency), "全てのケースでトークンが使用されているべき"
    assert all(e["efficiency"] > 0.1 for e in token_efficiency), "トークン効率が適切でない"

    # 大きなコンテキストでもトークン使用量が線形増加しない
    small_tokens = next(e["tokens_used"] for e in token_efficiency if e["case"] == "small")
    large_tokens = next(e["tokens_used"] for e in token_efficiency if e["case"] == "large")
    assert large_tokens <= small_tokens * 3, "トークン使用量の増加が適切でない"


# レート制限テスト
@pytest.mark.asyncio
async def test_rate_limit_handling(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """レート制限ハンドリングテスト"""
    # レート制限を低く設定
    ai_generator.rate_limit_remaining = 3

    responses = []
    for i in range(5):
        response = await ai_generator.generate_email_subject(
            sample_user_data, sample_job_data, sample_email_context
        )
        responses.append(response)

    # 最初の3回は成功、その後は失敗
    successful = sum(1 for r in responses if r.success)
    failed = sum(1 for r in responses if not r.success)

    assert successful == 3
    assert failed == 2

    # 失敗レスポンスにレート制限エラーが含まれる
    rate_limit_errors = [r for r in responses if not r.success and "Rate limit" in r.error_message]
    assert len(rate_limit_errors) == 2


# パフォーマンステスト
@pytest.mark.asyncio
async def test_ai_response_performance(ai_generator, sample_user_data, sample_job_data, sample_email_context):
    """AI応答パフォーマンステスト"""
    # 複数回実行して応答時間測定
    response_times = []

    for _ in range(10):
        response = await ai_generator.generate_email_subject(
            sample_user_data, sample_job_data, sample_email_context
        )
        if response.success:
            response_times.append(response.response_time_ms)

    # パフォーマンス要件確認
    avg_response_time = sum(response_times) / len(response_times)
    max_response_time = max(response_times)

    assert avg_response_time <= 200, f"平均応答時間が長すぎます: {avg_response_time}ms"
    assert max_response_time <= 500, f"最大応答時間が長すぎます: {max_response_time}ms"
    assert ai_generator.stats["avg_response_time"] <= 200


# 統合シナリオテスト
@pytest.mark.asyncio
async def test_full_ai_integration_scenario(ai_generator):
    """完全AI統合シナリオテスト"""
    # ユーザーセグメント別テスト
    user_segments = [
        {"user_id": 1, "location": "東京都", "type": "new", "preferences": ["IT"]},
        {"user_id": 2, "location": "大阪府", "type": "active", "preferences": ["営業"]},
        {"user_id": 3, "location": "名古屋市", "type": "returning", "preferences": ["デザイン"]}
    ]

    job_categories = [
        [{"application_name": "Python開発者", "salary": 2500, "daily_payment": True}],
        [{"application_name": "営業担当", "salary": 2000, "daily_payment": False}],
        [{"application_name": "UIデザイナー", "salary": 2200, "daily_payment": True}]
    ]

    email_context = {"delivery_time": "morning", "total_jobs": 30}

    results = []

    # 各セグメントで件名生成
    for user_data, jobs in zip(user_segments, job_categories):
        response = await ai_generator.generate_email_subject(user_data, jobs, email_context)
        results.append({
            "user_segment": user_data["type"],
            "location": user_data["location"],
            "success": response.success,
            "subject": response.content if response.success else None,
            "tokens": response.tokens_used
        })

    # 統合結果検証
    successful_results = [r for r in results if r["success"]]
    assert len(successful_results) >= 2, "最低2セグメントで成功すべき"

    # 各セグメントで異なる件名が生成される
    subjects = [r["subject"] for r in successful_results]
    assert len(set(subjects)) == len(subjects), "セグメント別に異なる件名が生成されるべき"

    # 統計確認
    total_stats = ai_generator.stats
    assert total_stats["total_requests"] >= 3
    assert total_stats["successful_generations"] >= 2
    assert total_stats["total_tokens_used"] > 0


def test_ai_statistics_tracking(ai_generator):
    """AI統計追跡テスト"""
    initial_stats = ai_generator.stats.copy()

    # 統計が正しく初期化されている
    assert initial_stats["total_requests"] == 0
    assert initial_stats["successful_generations"] == 0
    assert initial_stats["failed_generations"] == 0
    assert initial_stats["total_tokens_used"] == 0
    assert initial_stats["avg_response_time"] == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])