"""
Email Service モック
テスト設計書に基づくメール送信サービスのモック実装
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json
import random
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr


# Email Status Enum
class EmailStatus(str, Enum):
    QUEUED = "queued"
    SENDING = "sending"
    SENT = "sent"
    DELIVERED = "delivered"
    OPENED = "opened"
    CLICKED = "clicked"
    BOUNCED = "bounced"
    FAILED = "failed"


# Pydantic Models
class EmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str
    body_html: Optional[str] = None
    from_email: Optional[EmailStr] = "noreply@job-matching.com"
    reply_to: Optional[EmailStr] = None
    tags: Optional[List[str]] = []
    metadata: Optional[Dict[str, Any]] = {}


class EmailResponse(BaseModel):
    message_id: str
    status: EmailStatus
    queued_at: datetime


class EmailStatusUpdate(BaseModel):
    message_id: str
    status: EmailStatus
    timestamp: datetime
    details: Optional[Dict[str, Any]] = {}


@dataclass
class EmailRecord:
    """送信されたメールの記録"""
    message_id: str
    to: str
    subject: str
    body: str
    body_html: Optional[str] = None
    from_email: str = "noreply@job-matching.com"
    reply_to: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Status tracking
    status: EmailStatus = EmailStatus.QUEUED
    queued_at: datetime = field(default_factory=datetime.now)
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    opened_at: Optional[datetime] = None
    clicked_at: Optional[datetime] = None

    # Analytics
    open_count: int = 0
    click_count: int = 0

    # Error handling
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class MockEmailService:
    """メール送信サービスのモック実装"""

    def __init__(self):
        self.sent_emails: Dict[str, EmailRecord] = {}
        self.delivery_delay_range = (0.1, 2.0)  # 送信遅延（秒）
        self.failure_rate = 0.05  # 5%の失敗率
        self.bounce_rate = 0.02   # 2%のバウンス率
        self.open_rate = 0.25     # 25%の開封率
        self.click_rate = 0.05    # 5%のクリック率

        # Error simulation settings
        self.simulate_failures = False
        self.simulate_delays = True

        # Daily limits
        self.daily_limit = 10000
        self.daily_sent = 0
        self.last_reset_date = datetime.now().date()

    async def send_email(self, email_request: EmailRequest) -> EmailResponse:
        """メール送信のモック"""

        # Daily limit check
        await self._check_daily_limit()

        # Generate message ID
        message_id = f"mock_{uuid.uuid4().hex[:12]}"

        # Create email record
        email_record = EmailRecord(
            message_id=message_id,
            to=email_request.to,
            subject=email_request.subject,
            body=email_request.body,
            body_html=email_request.body_html,
            from_email=email_request.from_email,
            reply_to=email_request.reply_to,
            tags=email_request.tags or [],
            metadata=email_request.metadata or {}
        )

        # Store the record
        self.sent_emails[message_id] = email_record

        # Simulate asynchronous processing
        asyncio.create_task(self._process_email_async(message_id))

        self.daily_sent += 1

        return EmailResponse(
            message_id=message_id,
            status=EmailStatus.QUEUED,
            queued_at=email_record.queued_at
        )

    async def _process_email_async(self, message_id: str):
        """非同期でメールを処理"""
        email_record = self.sent_emails[message_id]

        try:
            # Simulate processing delay
            if self.simulate_delays:
                delay = random.uniform(*self.delivery_delay_range)
                await asyncio.sleep(delay)

            # Simulate failures
            if self.simulate_failures and random.random() < self.failure_rate:
                await self._mark_as_failed(email_record, "Simulated delivery failure")
                return

            # Mark as sending
            email_record.status = EmailStatus.SENDING

            # Simulate sending delay
            await asyncio.sleep(random.uniform(0.1, 0.5))

            # Simulate bounce
            if random.random() < self.bounce_rate:
                await self._mark_as_bounced(email_record, "Recipient mailbox full")
                return

            # Mark as sent
            email_record.status = EmailStatus.SENT
            email_record.sent_at = datetime.now()

            # Simulate delivery confirmation
            await asyncio.sleep(random.uniform(0.5, 2.0))
            email_record.status = EmailStatus.DELIVERED
            email_record.delivered_at = datetime.now()

            # Simulate user interactions
            await self._simulate_user_interactions(email_record)

        except Exception as e:
            await self._mark_as_failed(email_record, str(e))

    async def _mark_as_failed(self, email_record: EmailRecord, error_message: str):
        """メール送信失敗の処理"""
        email_record.status = EmailStatus.FAILED
        email_record.error_message = error_message
        email_record.retry_count += 1

        # Retry logic
        if email_record.retry_count < email_record.max_retries:
            await asyncio.sleep(60 * email_record.retry_count)  # Exponential backoff
            await self._process_email_async(email_record.message_id)

    async def _mark_as_bounced(self, email_record: EmailRecord, reason: str):
        """バウンス処理"""
        email_record.status = EmailStatus.BOUNCED
        email_record.error_message = reason

    async def _simulate_user_interactions(self, email_record: EmailRecord):
        """ユーザーのメール操作をシミュレート"""
        # Simulate email opens
        if random.random() < self.open_rate:
            await asyncio.sleep(random.uniform(60, 3600))  # 1-60分後に開封
            email_record.status = EmailStatus.OPENED
            email_record.opened_at = datetime.now()
            email_record.open_count += 1

            # Multiple opens simulation
            for _ in range(random.randint(0, 3)):
                if random.random() < 0.3:  # 30% chance of re-opening
                    await asyncio.sleep(random.uniform(300, 7200))
                    email_record.open_count += 1

            # Simulate clicks (only if opened)
            if random.random() < self.click_rate:
                await asyncio.sleep(random.uniform(10, 300))  # 10秒-5分後にクリック
                email_record.status = EmailStatus.CLICKED
                email_record.clicked_at = datetime.now()
                email_record.click_count += 1

    async def _check_daily_limit(self):
        """日次制限チェック"""
        today = datetime.now().date()
        if today > self.last_reset_date:
            self.daily_sent = 0
            self.last_reset_date = today

        if self.daily_sent >= self.daily_limit:
            raise HTTPException(
                status_code=429,
                detail="Daily email limit exceeded"
            )

    def get_email_status(self, message_id: str) -> Optional[EmailRecord]:
        """メールステータス取得"""
        return self.sent_emails.get(message_id)

    def get_sent_emails(
        self,
        recipient: Optional[str] = None,
        status: Optional[EmailStatus] = None,
        limit: int = 100
    ) -> List[EmailRecord]:
        """送信されたメールの確認用"""
        emails = list(self.sent_emails.values())

        if recipient:
            emails = [e for e in emails if e.to == recipient]

        if status:
            emails = [e for e in emails if e.status == status]

        # Sort by sent date (newest first)
        emails.sort(key=lambda x: x.queued_at, reverse=True)

        return emails[:limit]

    def get_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """分析データ取得"""
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        # Filter emails by date range
        filtered_emails = [
            email for email in self.sent_emails.values()
            if start_date <= email.queued_at <= end_date
        ]

        total_sent = len(filtered_emails)
        if total_sent == 0:
            return {"total_sent": 0}

        # Status counts
        status_counts = {}
        for status in EmailStatus:
            status_counts[status.value] = len([
                e for e in filtered_emails if e.status == status
            ])

        # Calculate rates
        delivered_count = status_counts.get(EmailStatus.DELIVERED.value, 0)
        opened_count = status_counts.get(EmailStatus.OPENED.value, 0)
        clicked_count = status_counts.get(EmailStatus.CLICKED.value, 0)
        bounced_count = status_counts.get(EmailStatus.BOUNCED.value, 0)
        failed_count = status_counts.get(EmailStatus.FAILED.value, 0)

        return {
            "total_sent": total_sent,
            "status_breakdown": status_counts,
            "delivery_rate": delivered_count / total_sent if total_sent > 0 else 0,
            "open_rate": opened_count / delivered_count if delivered_count > 0 else 0,
            "click_rate": clicked_count / opened_count if opened_count > 0 else 0,
            "bounce_rate": bounced_count / total_sent if total_sent > 0 else 0,
            "failure_rate": failed_count / total_sent if total_sent > 0 else 0,
            "total_opens": sum(e.open_count for e in filtered_emails),
            "total_clicks": sum(e.click_count for e in filtered_emails),
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }

    def clear_history(self):
        """テスト間でのクリーンアップ"""
        self.sent_emails.clear()
        self.daily_sent = 0

    def set_failure_rate(self, rate: float):
        """失敗率設定（テスト用）"""
        self.failure_rate = max(0.0, min(1.0, rate))

    def set_delivery_delay(self, min_delay: float, max_delay: float):
        """配信遅延設定（テスト用）"""
        self.delivery_delay_range = (min_delay, max_delay)


# FastAPI app for testing
app = FastAPI(title="Email Service Mock", version="1.0.0")
mock_service = MockEmailService()


@app.post("/send", response_model=EmailResponse)
async def send_email(email_request: EmailRequest):
    """メール送信エンドポイント"""
    return await mock_service.send_email(email_request)


@app.get("/status/{message_id}")
async def get_email_status(message_id: str):
    """メールステータス確認"""
    email_record = mock_service.get_email_status(message_id)
    if not email_record:
        raise HTTPException(status_code=404, detail="Email not found")

    return {
        "message_id": email_record.message_id,
        "status": email_record.status.value,
        "queued_at": email_record.queued_at,
        "sent_at": email_record.sent_at,
        "delivered_at": email_record.delivered_at,
        "opened_at": email_record.opened_at,
        "clicked_at": email_record.clicked_at,
        "open_count": email_record.open_count,
        "click_count": email_record.click_count,
        "error_message": email_record.error_message,
        "retry_count": email_record.retry_count
    }


@app.get("/emails")
async def get_sent_emails(
    recipient: Optional[str] = None,
    status: Optional[EmailStatus] = None,
    limit: int = 100
):
    """送信済みメール一覧"""
    emails = mock_service.get_sent_emails(recipient, status, limit)
    return [
        {
            "message_id": email.message_id,
            "to": email.to,
            "subject": email.subject,
            "status": email.status.value,
            "queued_at": email.queued_at,
            "tags": email.tags
        }
        for email in emails
    ]


@app.get("/analytics")
async def get_analytics(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """メール配信分析データ"""
    start_dt = datetime.fromisoformat(start_date) if start_date else None
    end_dt = datetime.fromisoformat(end_date) if end_date else None

    return mock_service.get_analytics(start_dt, end_dt)


@app.post("/simulate/failure-rate")
async def set_failure_rate(rate: float):
    """失敗率設定（テスト用）"""
    mock_service.set_failure_rate(rate)
    return {"message": f"Failure rate set to {rate}"}


@app.post("/simulate/delivery-delay")
async def set_delivery_delay(min_delay: float, max_delay: float):
    """配信遅延設定（テスト用）"""
    mock_service.set_delivery_delay(min_delay, max_delay)
    return {"message": f"Delivery delay set to {min_delay}-{max_delay} seconds"}


@app.delete("/clear")
async def clear_history():
    """履歴クリア（テスト用）"""
    mock_service.clear_history()
    return {"message": "Email history cleared"}


@app.get("/health")
async def health_check():
    """ヘルスチェック"""
    return {
        "status": "healthy",
        "total_emails": len(mock_service.sent_emails),
        "daily_sent": mock_service.daily_sent,
        "daily_limit": mock_service.daily_limit
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)