"""
OpenAI API モックサーバー
テスト設計書に基づくGPT-5 nano API のモック実装
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import random
import time
import json
import asyncio
from datetime import datetime


app = FastAPI(title="OpenAI API Mock", version="1.0.0")


# リクエスト・レスポンスモデル
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    max_tokens: Optional[int] = 150
    temperature: Optional[float] = 0.7
    top_p: Optional[float] = 1.0
    frequency_penalty: Optional[float] = 0
    presence_penalty: Optional[float] = 0


class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str


class UsageInfo(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class ChatCompletionResponse(BaseModel):
    id: str
    object: str
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: UsageInfo


# テスト用レスポンスデータ
EMAIL_SUBJECTS = [
    "🎯 あなたにピッタリの高時給バイト見つかりました！",
    "💰 時給1,800円〜！未経験歓迎の駅近バイト",
    "🌟 人気企業で働こう！今すぐ応募可能",
    "⚡ 急募！今週末からスタートできるお仕事",
    "🔥 人気沸騰中！飲食店スタッフ募集",
    "✨ 短期集中！イベントスタッフ大募集",
    "💪 体力に自信のある方歓迎！配送スタッフ",
    "🎨 クリエイティブなお仕事！デザインアシスタント",
    "📚 学生さん大歓迎！塾講師アルバイト",
    "🛒 接客好きな方必見！ショップスタッフ募集"
]

EMAIL_BODIES = {
    "high_salary": """
こんにちは、{user_name}さん！

あなたのプロフィールを拝見し、以下の高時給求人をご紹介します。

【おすすめポイント】
✅ 時給{salary}円以上
✅ 駅から徒歩3分以内
✅ 未経験者でも安心の研修制度
✅ シフト自由で学業との両立も可能

この機会をお見逃しなく！
""",
    "station_near": """
こんにちは、{user_name}さん！

通勤便利な駅近求人をご紹介します。

【アクセス抜群】
🚃 各駅から徒歩5分以内
🚃 雨の日も濡れずに通勤可能
🚃 終電を気にせず働ける立地

利便性重視のあなたにピッタリです！
""",
    "beginner_friendly": """
こんにちは、{user_name}さん！

未経験でも安心してスタートできるお仕事をご紹介します。

【安心のサポート体制】
👥 先輩スタッフが丁寧に指導
📖 充実の研修プログラム
💪 スキルアップ支援制度
🎯 個人のペースに合わせた成長環境

新しい挑戦を応援します！
"""
}

JOB_DESCRIPTIONS = [
    "カフェでのホールスタッフとして、お客様への接客とドリンク・フード提供を担当していただきます。",
    "コンビニエンスストアでの販売業務、レジ対応、商品陳列などを行っていただきます。",
    "居酒屋でのホール・キッチンスタッフとして、料理提供や接客サービスを担当していただきます。",
    "アパレルショップでの販売員として、商品説明や在庫管理、店舗運営をサポートしていただきます。",
    "塾講師として個別指導や集団授業を担当し、生徒の学習をサポートしていただきます。",
]

# 状態管理
request_history = []
error_simulation = {
    "rate_limit": False,
    "server_error": False,
    "timeout": False
}


@app.post("/v1/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(request: ChatCompletionRequest):
    """
    GPT-5 nano Chat Completions API のモック

    テスト用の固定レスポンスまたは動的生成レスポンスを返す
    """
    global request_history

    # リクエスト履歴を保存
    request_history.append({
        "timestamp": datetime.now(),
        "model": request.model,
        "messages": request.messages,
        "tokens_requested": request.max_tokens
    })

    # エラーシミュレーション
    if error_simulation["rate_limit"]:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please try again later."
        )

    if error_simulation["server_error"]:
        raise HTTPException(
            status_code=500,
            detail="Internal server error"
        )

    if error_simulation["timeout"]:
        await asyncio.sleep(30)  # タイムアウトをシミュレート

    # 実行時間をシミュレート（実際のAPIの応答時間を模擬）
    await asyncio.sleep(random.uniform(0.5, 2.0))

    # メッセージ内容に応じてレスポンスを生成
    user_message = request.messages[-1].content if request.messages else ""

    # コンテンツタイプを判定
    if "メール件名" in user_message or "subject" in user_message.lower():
        content = _generate_email_subject(user_message)
    elif "メール本文" in user_message or "email body" in user_message.lower():
        content = _generate_email_body(user_message)
    elif "求人説明" in user_message or "job description" in user_message.lower():
        content = _generate_job_description(user_message)
    else:
        content = "申し訳ございませんが、リクエストの内容を理解できませんでした。"

    # トークン数を計算（簡易実装）
    prompt_tokens = sum(len(msg.content.split()) for msg in request.messages)
    completion_tokens = len(content.split())
    total_tokens = prompt_tokens + completion_tokens

    response = ChatCompletionResponse(
        id=f"chatcmpl-{random.randint(100000, 999999)}",
        object="chat.completion",
        created=int(time.time()),
        model=request.model,
        choices=[
            ChatCompletionChoice(
                index=0,
                message=ChatMessage(role="assistant", content=content),
                finish_reason="stop"
            )
        ],
        usage=UsageInfo(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens
        )
    )

    return response


def _generate_email_subject(user_message: str) -> str:
    """メール件名を生成"""
    # ユーザーメッセージから求人タイプを推定
    if "高時給" in user_message or "高収入" in user_message:
        subjects = [s for s in EMAIL_SUBJECTS if "💰" in s or "時給" in s]
    elif "駅近" in user_message or "アクセス" in user_message:
        subjects = [s for s in EMAIL_SUBJECTS if "駅近" in s]
    elif "未経験" in user_message:
        subjects = [s for s in EMAIL_SUBJECTS if "未経験" in s or "歓迎" in s]
    else:
        subjects = EMAIL_SUBJECTS

    return random.choice(subjects)


def _generate_email_body(user_message: str) -> str:
    """メール本文を生成"""
    # ユーザー情報を抽出（実際の実装では構造化されたデータを使用）
    user_name = "太郎"  # テスト用固定値
    salary = "1500"    # テスト用固定値

    if "高時給" in user_message:
        template = EMAIL_BODIES["high_salary"]
        return template.format(user_name=user_name, salary=salary)
    elif "駅近" in user_message:
        template = EMAIL_BODIES["station_near"]
        return template.format(user_name=user_name)
    elif "未経験" in user_message:
        template = EMAIL_BODIES["beginner_friendly"]
        return template.format(user_name=user_name)
    else:
        # デフォルトテンプレート
        return f"""
こんにちは、{user_name}さん！

あなたにピッタリの求人をご紹介します。
詳細は下記リンクからご確認ください。

今すぐチェックして、理想のお仕事を見つけましょう！
"""


def _generate_job_description(user_message: str) -> str:
    """求人説明文を生成"""
    return random.choice(JOB_DESCRIPTIONS)


@app.get("/v1/models")
async def list_models():
    """利用可能なモデル一覧を返す"""
    return {
        "object": "list",
        "data": [
            {
                "id": "gpt-5-nano",
                "object": "model",
                "created": 1677610602,
                "owned_by": "openai"
            },
            {
                "id": "gpt-4",
                "object": "model",
                "created": 1677610602,
                "owned_by": "openai"
            }
        ]
    }


@app.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "requests_handled": len(request_history)
    }


@app.get("/mock/stats")
async def get_mock_stats():
    """モック統計情報"""
    return {
        "total_requests": len(request_history),
        "recent_requests": request_history[-10:] if request_history else [],
        "error_simulation": error_simulation
    }


@app.post("/mock/simulate-error")
async def simulate_error(error_type: str, enabled: bool = True):
    """エラーシミュレーション制御"""
    if error_type in error_simulation:
        error_simulation[error_type] = enabled
        return {
            "message": f"Error simulation '{error_type}' {'enabled' if enabled else 'disabled'}",
            "current_state": error_simulation
        }
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid error type: {error_type}"
        )


@app.delete("/mock/reset")
async def reset_mock():
    """モック状態をリセット"""
    global request_history, error_simulation
    request_history.clear()
    error_simulation = {
        "rate_limit": False,
        "server_error": False,
        "timeout": False
    }
    return {"message": "Mock state reset successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)