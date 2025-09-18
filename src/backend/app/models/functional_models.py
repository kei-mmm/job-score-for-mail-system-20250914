"""
関数型データモデル
Immutable データ構造とPure Functions による安全なデータアクセス

関数型設計原則:
- Immutable Data Classes: データの不変性
- Pure Functions: 副作用のないデータ操作
- Type Safety: 完全な型アノテーション
- Value Objects: ビジネスロジックを含むデータ型
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from uuid import UUID


class EmploymentType(Enum):
    """雇用形態"""

    FULL_TIME = 1
    PART_TIME = 3
    CONTRACT = 6
    TEMPORARY = 8


class ActionType(Enum):
    """ユーザーアクション種別"""

    VIEWED = "viewed"
    APPLIED = "applied"
    BOOKMARKED = "bookmarked"
    CLICKED = "clicked"


class DeliveryStatus(Enum):
    """配信ステータス"""

    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Money:
    """金額値オブジェクト"""

    amount: int
    currency: str = "JPY"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("金額は正の値である必要があります")

    def add(self, other: Money) -> Money:
        """金額加算"""
        if self.currency != other.currency:
            raise ValueError("通貨が異なります")
        return Money(self.amount + other.amount, self.currency)

    def multiply(self, factor: float) -> Money:
        """金額乗算"""
        return Money(int(self.amount * factor), self.currency)

    def is_greater_than(self, other: Money) -> bool:
        """金額比較"""
        if self.currency != other.currency:
            raise ValueError("通貨が異なります")
        return self.amount > other.amount


@dataclass(frozen=True)
class SalaryRange:
    """給与範囲値オブジェクト"""

    min_salary: Money
    max_salary: Money

    def __post_init__(self) -> None:
        if self.min_salary.is_greater_than(self.max_salary):
            raise ValueError("最低給与は最高給与以下である必要があります")

    def average(self) -> Money:
        """平均給与計算"""
        avg_amount = (self.min_salary.amount + self.max_salary.amount) // 2
        return Money(avg_amount, self.min_salary.currency)

    def contains(self, salary: Money) -> bool:
        """給与範囲チェック"""
        return (
            not self.min_salary.is_greater_than(salary)
            and not salary.is_greater_than(self.max_salary)
        )


@dataclass(frozen=True)
class Location:
    """所在地値オブジェクト"""

    prefecture_code: int
    city_code: Optional[int] = None
    area_name: Optional[str] = None

    def __post_init__(self) -> None:
        if not (1 <= self.prefecture_code <= 47):
            raise ValueError("都道府県コードは1-47の範囲である必要があります")

    def is_same_prefecture(self, other: Location) -> bool:
        """同一都道府県チェック"""
        return self.prefecture_code == other.prefecture_code

    def is_same_city(self, other: Location) -> bool:
        """同一市区町村チェック"""
        return (
            self.prefecture_code == other.prefecture_code
            and self.city_code == other.city_code
        )


@dataclass(frozen=True)
class JobScore:
    """求人スコア値オブジェクト"""

    basic_score: float
    seo_score: float
    personalized_score: float

    def __post_init__(self) -> None:
        for score in [self.basic_score, self.seo_score, self.personalized_score]:
            if not (0.0 <= score <= 100.0):
                raise ValueError("スコアは0-100の範囲である必要があります")

    def total_score(self, weights: ScoreWeights) -> float:
        """重み付き総合スコア計算"""
        return (
            self.basic_score * weights.basic_weight
            + self.seo_score * weights.seo_weight
            + self.personalized_score * weights.personalized_weight
        )

    def is_high_score(self, threshold: float = 70.0) -> bool:
        """高スコア判定"""
        weights = ScoreWeights.default()
        return self.total_score(weights) >= threshold


@dataclass(frozen=True)
class ScoreWeights:
    """スコア重み値オブジェクト"""

    basic_weight: float
    seo_weight: float
    personalized_weight: float

    def __post_init__(self) -> None:
        total = self.basic_weight + self.seo_weight + self.personalized_weight
        if abs(total - 1.0) > 0.001:  # 浮動小数点誤差を考慮
            raise ValueError("重みの合計は1.0である必要があります")

    @classmethod
    def default(cls) -> ScoreWeights:
        """デフォルト重み"""
        return cls(basic_weight=0.30, seo_weight=0.35, personalized_weight=0.35)

    @classmethod
    def for_new_user(cls) -> ScoreWeights:
        """新規ユーザー向け重み"""
        return cls(basic_weight=0.50, seo_weight=0.50, personalized_weight=0.0)


@dataclass(frozen=True)
class Job:
    """求人イミュータブルモデル"""

    job_id: int
    application_name: str
    company_name: str
    employment_type: EmploymentType
    salary_range: SalaryRange
    location: Location
    fee: Money
    job_contents: str
    registration_date: datetime
    end_date: datetime
    is_active: bool = True
    welfare: Optional[str] = None
    requirements: Optional[str] = None
    score: Optional[JobScore] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.registration_date >= self.end_date:
            raise ValueError("登録日は終了日より前である必要があります")

    def is_expired(self, current_date: Optional[datetime] = None) -> bool:
        """期限切れチェック"""
        if current_date is None:
            current_date = datetime.now()
        return current_date >= self.end_date

    def is_eligible_for_matching(self) -> bool:
        """マッチング対象チェック"""
        return (
            self.is_active
            and not self.is_expired()
            and self.employment_type in [
                EmploymentType.PART_TIME,
                EmploymentType.CONTRACT,
                EmploymentType.TEMPORARY,
            ]
            and self.fee.amount >= 500
        )

    def with_score(self, score: JobScore) -> Job:
        """スコア付きJobインスタンス作成"""
        return Job(
            job_id=self.job_id,
            application_name=self.application_name,
            company_name=self.company_name,
            employment_type=self.employment_type,
            salary_range=self.salary_range,
            location=self.location,
            fee=self.fee,
            job_contents=self.job_contents,
            registration_date=self.registration_date,
            end_date=self.end_date,
            is_active=self.is_active,
            welfare=self.welfare,
            requirements=self.requirements,
            score=score,
            metadata=self.metadata,
        )


@dataclass(frozen=True)
class User:
    """ユーザーイミュータブルモデル"""

    user_id: UUID
    email: str
    is_active: bool
    registration_date: datetime
    last_login_date: Optional[datetime] = None
    preferred_locations: List[Location] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_new_user(self, days_threshold: int = 30) -> bool:
        """新規ユーザー判定"""
        if self.last_login_date is None:
            return True

        threshold_date = datetime.now().replace(
            hour=0, minute=0, second=0, microsecond=0
        ) - datetime.timedelta(days=days_threshold)
        return self.registration_date >= threshold_date

    def get_user_type(self) -> str:
        """ユーザータイプ取得"""
        if self.is_new_user():
            return "new_user"
        elif self.last_login_date is None:
            return "inactive_user"
        else:
            days_since_login = (datetime.now() - self.last_login_date).days
            if days_since_login <= 7:
                return "active_user"
            elif days_since_login <= 30:
                return "regular_user"
            else:
                return "dormant_user"


@dataclass(frozen=True)
class UserAction:
    """ユーザーアクションイミュータブルモデル"""

    action_id: UUID
    user_id: UUID
    job_id: int
    action_type: ActionType
    action_date: datetime
    location: Optional[Location] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_recent(self, days: int = 30) -> bool:
        """最近のアクションかチェック"""
        threshold_date = datetime.now() - datetime.timedelta(days=days)
        return self.action_date >= threshold_date

    def is_application(self) -> bool:
        """応募アクションかチェック"""
        return self.action_type == ActionType.APPLIED


@dataclass(frozen=True)
class UserProfile:
    """ユーザープロファイルイミュータブルモデル"""

    user_id: UUID
    preferred_locations: List[Location]
    preferred_employment_types: List[EmploymentType]
    preferred_salary_range: Optional[SalaryRange]
    applied_job_count: int
    total_applications: int
    avg_applied_score: float
    first_application_date: Optional[datetime]
    last_application_date: Optional[datetime]
    profile_updated_date: datetime

    def is_experienced_user(self) -> bool:
        """経験豊富ユーザー判定"""
        return self.total_applications >= 10

    def get_activity_level(self) -> str:
        """活動レベル取得"""
        if self.total_applications == 0:
            return "no_activity"
        elif self.total_applications <= 3:
            return "low_activity"
        elif self.total_applications <= 10:
            return "medium_activity"
        else:
            return "high_activity"

    def prefers_location(self, location: Location) -> bool:
        """所在地好みチェック"""
        return any(
            pref_loc.is_same_prefecture(location) for pref_loc in self.preferred_locations
        )


@dataclass(frozen=True)
class EmailQueue:
    """メール配信キューイミュータブルモデル"""

    queue_id: UUID
    user_id: UUID
    delivery_date: datetime
    user_name: str
    user_location: str
    email_subject: Optional[str]
    email_content: Optional[str]
    top5_jobs: List[Job]
    regional_jobs: List[Job]
    special_jobs: List[Job]
    total_job_count: int
    delivery_status: DeliveryStatus
    created_date: datetime
    sent_date: Optional[datetime] = None

    def is_ready_for_delivery(self) -> bool:
        """配信準備完了チェック"""
        return (
            self.delivery_status == DeliveryStatus.PENDING
            and self.email_subject is not None
            and self.email_content is not None
            and len(self.top5_jobs) > 0
        )

    def total_recommended_jobs(self) -> int:
        """推薦求人総数"""
        return len(self.top5_jobs) + len(self.regional_jobs) + len(self.special_jobs)

    def mark_as_sent(self, sent_date: Optional[datetime] = None) -> EmailQueue:
        """送信済みマーク"""
        if sent_date is None:
            sent_date = datetime.now()

        return EmailQueue(
            queue_id=self.queue_id,
            user_id=self.user_id,
            delivery_date=self.delivery_date,
            user_name=self.user_name,
            user_location=self.user_location,
            email_subject=self.email_subject,
            email_content=self.email_content,
            top5_jobs=self.top5_jobs,
            regional_jobs=self.regional_jobs,
            special_jobs=self.special_jobs,
            total_job_count=self.total_job_count,
            delivery_status=DeliveryStatus.SENT,
            created_date=self.created_date,
            sent_date=sent_date,
        )


# Factory Functions
def create_job(
    job_id: int,
    application_name: str,
    company_name: str,
    employment_type_code: int,
    min_salary: int,
    max_salary: int,
    prefecture_code: int,
    fee_amount: int,
    job_contents: str,
    end_date: datetime,
    city_code: Optional[int] = None,
    welfare: Optional[str] = None,
    requirements: Optional[str] = None,
) -> Job:
    """求人ファクトリー関数"""
    employment_type = EmploymentType(employment_type_code)
    salary_range = SalaryRange(Money(min_salary), Money(max_salary))
    location = Location(prefecture_code, city_code)
    fee = Money(fee_amount)

    return Job(
        job_id=job_id,
        application_name=application_name,
        company_name=company_name,
        employment_type=employment_type,
        salary_range=salary_range,
        location=location,
        fee=fee,
        job_contents=job_contents,
        registration_date=datetime.now(),
        end_date=end_date,
        welfare=welfare,
        requirements=requirements,
    )


def create_user(user_id: UUID, email: str) -> User:
    """ユーザーファクトリー関数"""
    return User(
        user_id=user_id,
        email=email,
        is_active=True,
        registration_date=datetime.now(),
    )


def create_user_action(
    user_id: UUID, job_id: int, action_type_str: str
) -> UserAction:
    """ユーザーアクションファクトリー関数"""
    action_type = ActionType(action_type_str)

    return UserAction(
        action_id=UUID(),
        user_id=user_id,
        job_id=job_id,
        action_type=action_type,
        action_date=datetime.now(),
    )


# Validation Functions
def validate_job(job: Job) -> List[str]:
    """求人バリデーション"""
    errors = []

    if not job.application_name.strip():
        errors.append("求人名は必須です")

    if not job.company_name.strip():
        errors.append("企業名は必須です")

    if job.fee.amount < 500:
        errors.append("手数料は500円以上である必要があります")

    if len(job.job_contents) < 10:
        errors.append("求人内容は10文字以上である必要があります")

    return errors


def validate_user(user: User) -> List[str]:
    """ユーザーバリデーション"""
    errors = []

    if "@" not in user.email:
        errors.append("有効なメールアドレスである必要があります")

    return errors


# Query Helper Functions
def filter_jobs_by_location(jobs: List[Job], location: Location) -> List[Job]:
    """所在地でフィルタリング"""
    return [job for job in jobs if job.location.is_same_prefecture(location)]


def filter_jobs_by_employment_type(
    jobs: List[Job], employment_types: List[EmploymentType]
) -> List[Job]:
    """雇用形態でフィルタリング"""
    return [job for job in jobs if job.employment_type in employment_types]


def filter_jobs_by_salary_range(
    jobs: List[Job], min_salary: Money, max_salary: Money
) -> List[Job]:
    """給与範囲でフィルタリング"""
    target_range = SalaryRange(min_salary, max_salary)
    return [
        job
        for job in jobs
        if target_range.contains(job.salary_range.average())
        or job.salary_range.contains(target_range.average())
    ]


def sort_jobs_by_score(jobs: List[Job], weights: Optional[ScoreWeights] = None) -> List[Job]:
    """スコア順でソート"""
    if weights is None:
        weights = ScoreWeights.default()

    def get_total_score(job: Job) -> float:
        if job.score is None:
            return 0.0
        return job.score.total_score(weights)

    return sorted(jobs, key=get_total_score, reverse=True)


def group_jobs_by_location(jobs: List[Job]) -> Dict[int, List[Job]]:
    """所在地別グループ化"""
    groups = {}
    for job in jobs:
        pref_code = job.location.prefecture_code
        if pref_code not in groups:
            groups[pref_code] = []
        groups[pref_code].append(job)
    return groups