# 関数型求人マッチングシステム - Python実装

Black/PEP8準拠の関数型アーキテクチャによる求人マッチングシステムの実装。

## 🏗️ アーキテクチャ概要

### 関数型設計原則

1. **Pure Functions**: 副作用なし、同じ入力に対して同じ出力
2. **Immutable Data**: データの不変性を保持
3. **Function Composition**: 小さな関数の組み合わせ
4. **Type Safety**: 完全な型アノテーション
5. **Error Handling**: Result型を使った安全なエラー処理

### ディレクトリ構造

```
src/backend/app/
├── functional_main.py              # メインエントリーポイント
├── functional_config.py            # 設定管理（Immutable）
├── models/
│   └── functional_models.py        # イミュータブルデータモデル
├── services/scoring/
│   ├── functional_basic_score.py   # 基礎スコア計算（関数型）
│   └── functional_seo_score.py     # SEOスコア計算（関数型）
└── batch/
    └── functional_processors.py    # バッチ処理（関数型）
```

## 🚀 実行方法

### 基本コマンド

```bash
# 日次バッチ実行
python src/backend/app/functional_main.py --mode daily_batch

# スコア計算テスト
python src/backend/app/functional_main.py --mode scoring --job-ids 1,2,3,4,5

# 単一フェーズテスト
python src/backend/app/functional_main.py --mode phase --phase-name matching

# 統合テスト実行
python src/backend/app/functional_main.py --mode test
```

### 設定オプション

```bash
# データベースURL指定
--database-url postgresql://localhost:5432/jobmatching

# ログレベル設定
--log-level DEBUG

# 設定ファイル指定
--config-file config/production.env
```

## 📊 コア機能

### 1. スコア計算システム（関数型）

#### 基礎スコア計算
```python
from app.services.scoring.functional_basic_score import calculate_basic_scores

# Pure Function - 副作用なし
scores = calculate_basic_scores(db_session, [1, 2, 3, 4, 5])
# 戻り値: {job_id: basic_score} 辞書
```

#### SEOスコア計算
```python
from app.services.scoring.functional_seo_score import calculate_seo_scores

# Immutable データによる安全なスコア計算
seo_scores = calculate_seo_scores(db_session, job_ids)
```

### 2. イミュータブルデータモデル

#### 求人モデル
```python
from app.models.functional_models import Job, Money, SalaryRange, Location

# 不変データオブジェクト
job = Job(
    job_id=1,
    application_name="エンジニア求人",
    company_name="テック株式会社",
    employment_type=EmploymentType.PART_TIME,
    salary_range=SalaryRange(Money(1000), Money(2000)),
    location=Location(prefecture_code=13, city_code=101),
    fee=Money(800),
    job_contents="Python開発",
    registration_date=datetime.now(),
    end_date=datetime.now() + timedelta(days=30)
)

# 不変性チェック
job.is_eligible_for_matching()  # True/False
job.is_expired()  # True/False
```

#### 値オブジェクト
```python
# 金額値オブジェクト
salary = Money(1500, "JPY")
bonus = Money(500, "JPY")
total = salary.add(bonus)  # Money(2000, "JPY")

# 給与範囲値オブジェクト
salary_range = SalaryRange(Money(1000), Money(2000))
average = salary_range.average()  # Money(1500, "JPY")
```

### 3. バッチ処理システム（関数型）

#### Result型による安全なエラー処理
```python
from app.batch.functional_processors import execute_daily_batch

result = execute_daily_batch(db_session)

if result.is_success():
    processing_result = result.value
    print(f"処理完了: {processing_result.processed_count}件")
else:
    print(f"処理失敗: {result.error}")
```

#### 関数合成によるパイプライン
```python
# 各フェーズの処理関数を合成
pipeline = compose_processors(
    log_processing_result("データ取込")(
        measure_execution_time(safe_processor(job_import_processor))
    ),
    log_processing_result("スコア計算")(
        measure_execution_time(safe_processor(scoring_processor))
    ),
    # ... 他のフェーズ
)

# パイプライン実行
result = pipeline(db_session, context)
```

### 4. 設定管理（Immutable）

#### 型安全な設定
```python
from app.functional_config import get_config, Environment

# 環境別設定取得
config = get_config(Environment.PRODUCTION)

# 不変設定オブジェクト
print(config.database.url)
print(config.score.basic_weight)
print(config.batch.scoring_batch_size)

# 型安全チェック
config.is_production()  # True/False
config.should_use_mock_email()  # True/False
```

## 🔧 開発・テスト

### 環境設定

```bash
# 開発環境
export ENVIRONMENT=development
export DEBUG=true
export LOG_LEVEL=DEBUG

# テスト環境
export ENVIRONMENT=testing
export DATABASE_URL=sqlite:///:memory:
```

### 型チェック

```bash
# mypy による型チェック
mypy src/backend/app/functional_*.py

# 型エラー例
# error: Argument 1 to "add" of "Money" has incompatible type "str"; expected "Money"
```

### テスト実行

```bash
# 統合テスト
python src/backend/app/functional_main.py --mode test

# 個別機能テスト
python src/backend/app/functional_main.py --mode scoring --job-ids 1,2,3
```

## 📈 パフォーマンス特性

### メモリ効率

- **Immutable Data**: ガベージコレクション効率化
- **Pure Functions**: メモリリーク防止
- **Lazy Evaluation**: 大量データの効率的処理

### 処理能力

```
基礎スコア計算: 5,000件/バッチ
SEOスコア計算: 5,000件/バッチ
マッチング処理: 50ユーザー/バッチ
総処理能力: 40万件マッチング/日
```

### エラー耐性

- **Result型**: 例外安全なエラー処理
- **Validation**: データ整合性保証
- **Retry機能**: 自動リトライによる耐障害性

## 🔍 関数型パターン使用例

### 1. Map/Filter/Reduce

```python
# 求人フィルタリング（関数型スタイル）
def filter_jobs_by_location(jobs: List[Job], location: Location) -> List[Job]:
    return list(filter(
        lambda job: job.location.is_same_prefecture(location),
        jobs
    ))

# スコア別ソート
def sort_jobs_by_score(jobs: List[Job]) -> List[Job]:
    return sorted(
        jobs,
        key=lambda job: job.score.total_score(ScoreWeights.default()) if job.score else 0,
        reverse=True
    )
```

### 2. Function Composition

```python
# 部分適用とカリー化
calculate_score_with_context = partial(
    calculate_basic_score_for_job,
    area_stats=area_stats,
    company_popularity=company_popularity
)

# Map適用
score_results = list(map(calculate_score_with_context, job_data_list))
```

### 3. Monadic Error Handling

```python
# Result型チェーン
result = (
    fetch_jobs(db, job_ids)
    .flat_map(lambda jobs: validate_jobs(jobs))
    .flat_map(lambda valid_jobs: calculate_scores(valid_jobs))
    .map(lambda scores: format_results(scores))
)

if result.is_success():
    final_results = result.value
else:
    logger.error(f"処理失敗: {result.error}")
```

## 🛡️ 型安全性

### 完全な型アノテーション

```python
def calculate_basic_scores_functional(
    db: Session, job_ids: List[int]
) -> Dict[int, float]:
    """型安全なスコア計算"""
    pass

# TypedDict によるデータ構造定義
class JobBasicData(TypedDict):
    job_id: int
    min_salary: Optional[int]
    max_salary: Optional[int]
    # ...
```

### 実行時バリデーション

```python
@dataclass(frozen=True)
class Money:
    amount: int
    currency: str = "JPY"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("金額は正の値である必要があります")
```

## 🌟 利点

### 1. 保守性

- **Pure Functions**: 副作用がないため理解・テストが容易
- **Immutable Data**: データ競合なし、デバッグ容易
- **Type Safety**: 実行時エラーの大幅減少

### 2. 信頼性

- **関数合成**: 小さな確実な部品の組み合わせ
- **Result型**: 例外安全なエラー処理
- **Validation**: データ整合性の保証

### 3. スケーラビリティ

- **State-less**: 水平スケーリング容易
- **Cache-friendly**: Pure Functionsのメモ化
- **Parallel-safe**: データ競合なし

## 📝 コーディング規約

### Black/PEP8準拠

```python
# 行長: 88文字
# インデント: 4スペース
# インポート順: isort準拠

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
```

### 命名規約

```python
# 関数: スネークケース
def calculate_basic_scores() -> Dict[int, float]:
    pass

# クラス: パスカルケース
class JobBasicData(TypedDict):
    pass

# 定数: 大文字
MAX_SEO_SCORE = 100.0
```

## 🚀 今後の拡張

### 1. 並列処理

```python
# concurrent.futures による並列実行
def parallel_processor(
    processors: List[ProcessorFunction],
    max_workers: int = 4
) -> ProcessorFunction:
    pass
```

### 2. ストリーミング処理

```python
# Generator による遅延評価
def stream_job_processing(job_ids: Iterator[int]) -> Iterator[JobScore]:
    pass
```

### 3. 関数型DB アクセス

```python
# SQLAlchemy + 関数型パターン
def fetch_jobs_functional(
    db: Session,
    filters: List[Callable[[Query], Query]]
) -> List[Job]:
    pass
```

---

この関数型実装により、保守性・信頼性・スケーラビリティを大幅に向上させた求人マッチングシステムが構築されました。