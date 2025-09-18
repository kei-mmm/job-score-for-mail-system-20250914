# スコアリングアルゴリズム実装仕様

**作成日**: 2025-09-17
**スキーマバージョン**: 2.0.0
**対応モデル**: `src/backend/app/models/job.py`, `src/backend/app/models/user.py`, `src/backend/app/models/keyword.py`

## 1. 概要

バイト求人マッチングシステムの核となるスコアリングアルゴリズムの詳細実装仕様です。3つのスコア要素（基礎スコア、SEOスコア、パーソナライズスコア）を統合し、ユーザーごとの最適化された求人推薦を実現します。

## 2. スコア計算アーキテクチャ

### 2.1 総合スコア構成

```python
# 総合スコア = (基礎スコア * 0.30) + (SEOスコア * 0.35) + (パーソナライズスコア * 0.35)
total_score = (basic_score * 0.30) + (seo_score * 0.35) + (personalized_score * 0.35)

# 各スコアの範囲: 0-100
# 総合スコアの範囲: 0-100
```

### 2.2 データモデル対応

実装は以下のモデルと整合します：

- **Jobs**: 求人の基本情報とfee（スコア計算の核）
- **UserProfiles**: ユーザーの応募履歴プロファイル（パーソナライズスコア用）
- **SemrushKeywords**: SEOキーワードデータ（SEOスコア用）
- **JobEnrichment**: 計算済みスコアの保存先

## 3. 基礎スコア計算（0-100）

### 3.1 計算式と重み

```python
def calculate_basic_score(job, area_stats, company_popularity):
    """
    基礎スコアを0-100の範囲で計算
    データモデル: Jobs, 各種マスターテーブル
    """
    # fee が500円以下の求人はスコア0
    if job.fee <= 500:
        return 0

    # 平均時給の算出（min_salary, max_salaryを使用）
    avg_wage = (job.min_salary + job.max_salary) / 2 if job.max_salary else job.min_salary

    # 各要素スコアを計算
    hourly_wage_score = normalize_hourly_wage(avg_wage, area_stats)
    fee_score = normalize_fee(job.fee)
    popularity_score = calculate_company_popularity_score(job.endcl_cd, company_popularity)

    # 重み付け合成
    basic_score = (
        hourly_wage_score * 0.40 +    # 時給
        fee_score * 0.30 +             # 応募単価報酬
        popularity_score * 0.30        # 企業人気度（endcl_cdベース）
    )

    return min(100, max(0, basic_score))
```

### 3.2 時給正規化（Z-score方式）

```python
def normalize_hourly_wage(wage, area_stats):
    """
    データソース: Jobs.min_salary, Jobs.max_salary
    参照: prefecture_master, city_master
    """
    area_avg = area_stats['avg_wage']
    area_std = area_stats['std_wage']

    # z-scoreを使って正規化し、0-100に変換
    z_score = (wage - area_avg) / area_std if area_std > 0 else 0
    # z-score -2 to +2 を 0 to 100 にマップ
    return min(100, max(0, (z_score + 2) * 25))
```

### 3.3 手数料スコア

```python
def normalize_fee(fee):
    """
    データソース: Jobs.fee
    """
    if fee <= 500:
        return 0
    elif fee <= 1000:
        return fee / 10  # 500円=50点、1000円=100点
    else:
        return 100  # 1000円超は満点
```

### 3.4 企業人気度スコア

```python
def calculate_company_popularity_score(endcl_cd, company_popularity):
    """
    企業人気度スコア（endcl_cdベース、360日データ）
    データソース: Jobs.endcl_cd, UserActions（360日分の応募数集計）
    """
    if endcl_cd in company_popularity:
        application_count = company_popularity[endcl_cd]
        # 応募数を0-100にマッピング（50件以上で満点）
        return min(100, application_count * 2)
    else:
        return 30  # デフォルト中間スコア
```

## 4. SEOスコア計算（0-100）

### 4.1 キーワードマッチングロジック

```python
def calculate_seo_score(job, processed_keywords_df):
    """
    SEOスコアの計算（フィールドごとの重み付け対応）
    データソース: SemrushKeywords, KeywordScoring
    """
    seo_score = 0
    matched_keywords = []

    # フィールドごとの検索対象と重み
    search_fields = {
        'application_name': {'weight': 2.0, 'content': job.application_name},
        'job_contents': {'weight': 1.5, 'content': job.job_contents},
        'company_name': {'weight': 1.2, 'content': job.company_name},
        'welfare': {'weight': 1.0, 'content': job.welfare},
        'requirement': {'weight': 0.8, 'content': job.requirement}
    }

    # キーワードマッチングとスコア計算
    for _, keyword_row in processed_keywords_df.iterrows():
        keyword = keyword_row['processed_keyword']
        volume = keyword_row['volume']
        intent = keyword_row['intent']

        max_field_score = 0
        matched_field = None

        for field_name, field_info in search_fields.items():
            if field_info['content'] and keyword.lower() in field_info['content'].lower():
                # 検索ボリュームと意図に応じた基本スコア
                intent_multiplier = get_intent_multiplier(intent)

                # 基本スコア（ボリュームベース）
                if volume >= 10000:
                    base_score = 15
                elif volume >= 5000:
                    base_score = 10
                elif volume >= 1000:
                    base_score = 7
                elif volume >= 500:
                    base_score = 5
                else:
                    base_score = 3

                field_weight = field_info['weight']

                # 意図による倍率
                # Commercial Intent: 1.5x, Informational: 1.2x, Navigational: 1.0x

                field_score = base_score * intent_multiplier * field_weight

                # 最も高いスコアのフィールドを採用
                if field_score > max_field_score:
                    max_field_score = field_score
                    matched_field = field_name

        # キーワードがマッチした場合
        if max_field_score > 0:
            seo_score += max_field_score
            matched_keywords.append({
                'keyword': keyword,
                'field': matched_field,
                'volume': volume,
                'intent': intent,
                'score': max_field_score,
                'base_score': max_field_score
            })

    # 最大100点に正規化
    final_seo_score = min(100, seo_score)

    return final_seo_score, matched_keywords
```

### 4.2 検索意図による重み係数

```python
def get_intent_multiplier(intent):
    """検索意図による倍率係数"""
    intent_weights = {
        'Commercial': 1.5,      # 応募意図が高い
        'Informational': 1.2,   # 情報収集段階
        'Navigational': 1.0,    # 特定サイト探し
        'Transactional': 1.4    # 行動意図
    }
    return intent_weights.get(intent, 1.0)
```

## 5. パーソナライズスコア計算（0-100）

### 5.1 実数計算方式

```python
def calculate_personalized_score(job, user_profile):
    """
    user_profilesテーブルのデータに基づいた実数計算によるパーソナライズスコア
    データソース: UserProfiles（応募履歴プロファイル）
    """
    if not user_profile or user_profile.total_applications == 0:
        return 50  # デフォルトスコア（応募履歴がない場合）

    score_components = []

    # 1. 地域マッチング（都道府県レベル）
    if user_profile.applied_pref_cds:
        pref_frequencies = parse_frequency_string(user_profile.applied_pref_cds)
        pref_matches = calculate_location_match_score(
            job.pref_cd, pref_frequencies
        )
        score_components.append(pref_matches)

    # 2. 地域マッチング（市区町村レベル）
    if user_profile.applied_city_cds:
        city_frequencies = parse_frequency_string(user_profile.applied_city_cds)
        city_matches = calculate_location_match_score(
            job.city_cd, city_frequencies
        )
        score_components.append(city_matches)

    # 3. 職種マッチング（大分類）
    if user_profile.applied_occupation_cd1s:
        occupation_frequencies = parse_frequency_string(user_profile.applied_occupation_cd1s)
        occupation_matches = calculate_category_match_score(
            job.occupation_cd1, occupation_frequencies
        )
        score_components.append(occupation_matches)

    # 4. 雇用形態マッチング
    if user_profile.applied_employment_type_cds:
        employment_frequencies = parse_frequency_string(user_profile.applied_employment_type_cds)
        employment_matches = calculate_category_match_score(
            job.employment_type_cd, employment_frequencies
        )
        score_components.append(employment_matches)

    # 5. 給与タイプマッチング
    if user_profile.applied_salary_type_cds:
        salary_type_frequencies = parse_frequency_string(user_profile.applied_salary_type_cds)
        salary_type_matches = calculate_category_match_score(
            job.salary_type_cd, salary_type_frequencies
        )
        score_components.append(salary_type_matches)

    # 6. 給与レンジマッチング
    if user_profile.applied_salary_stats:
        salary_matches = calculate_salary_range_match_score(
            (job.min_salary + job.max_salary) / 2 if job.max_salary else job.min_salary,
            user_profile.applied_salary_stats
        )
        score_components.append(salary_matches)

    # 7. 同じ企業への応募を抑制するためのネガティブスコア
    if user_profile.applied_endcl_cds:
        endcl_frequencies = parse_frequency_string(user_profile.applied_endcl_cds)
        endcl_matches = calculate_exact_match_score(
            job.endcl_cd, endcl_frequencies
        )
        score_components.append(endcl_matches)

    # 重み付け平均を計算
    weights = [20, 15, 25, 15, 10, 20, -5]  # 企業重複はネガティブ
    total_weight = sum(abs(w) for w in weights)

    if score_components:
        weighted_score = sum(s * w for s, w in zip(score_components, weights))
        final_score = (weighted_score / total_weight) if total_weight > 0 else 50
    else:
        final_score = 50

    return min(100, max(0, final_score))
```

### 5.2 スコア計算関数群

```python
def calculate_location_match_score(job_value, user_frequencies):
    """
    地域マッチングスコア計算
    """
    if job_value in user_frequencies:
        frequency = user_frequencies[job_value]
        total_applications = sum(user_frequencies.values())
        match_rate = frequency / total_applications

        # 高頻度地域は高スコア
        return min(100, match_rate * 200)
    else:
        # 未応募地域は低スコア
        return 20

def calculate_category_match_score(job_value, user_frequencies):
    """
    カテゴリマッチングスコア計算
    """
    if job_value in user_frequencies:
        frequency = user_frequencies[job_value]
        total_applications = sum(user_frequencies.values())
        match_rate = frequency / total_applications

        return min(100, match_rate * 150)
    else:
        return 30

def calculate_salary_range_match_score(job_salary, user_salary_stats):
    """
    給与レンジマッチングスコア計算
    """
    if not job_salary or not user_salary_stats:
        return 50

    user_avg = user_salary_stats.get('avg', 0)
    user_std = user_salary_stats.get('std', 0)

    if user_avg > 0:
        # ユーザーの給与レンジ内かチェック
        if user_avg - user_std <= job_salary <= user_avg + user_std:
            # 範囲内は高スコア
            distance_from_avg = abs(job_salary - user_avg)
            max_distance = user_std if user_std > 0 else user_avg * 0.2
            score = 100 - (distance_from_avg / max_distance * 50)
            return min(100, max(50, score))
        else:
            return 100
    else:
        # 平均との差を評価
        distance = abs(job_salary - user_avg)
        # 差が大きいほど低スコア（最低20点）
        score = max(20, 70 - (distance / 500 * 10))

    return score

def calculate_exact_match_score(job_value, user_frequencies):
    """
    完全一致スコア計算（企業コード）
    """
    if job_value in user_frequencies:
        frequency = user_frequencies[job_value]

        # 過去に応募済みの企業は低スコア（重複応募を避ける）
        if frequency >= 3:
            return 10  # 3回以上応募済み：最低スコア
        elif frequency == 2:
            return 20  # 2回応募済み：低スコア
        elif frequency == 1:
            return 30  # 1回応募済み：やや低スコア
    else:
        return 70  # 未応募の企業：高スコア（新しい企業を推奨）
```

## 6. 40件選定アルゴリズム

### 6.1 セクション構成

6つのセクションで合計40件を選定：

1. **編集部おすすめの人気バイト（5件）**: fee × 応募クリック数のスコア上位
2. **あなたにおすすめ求人TOP5（5件）**: パーソナライズスコア上位
3. **地域別おすすめTOP10（10件）**: 推定都道府県の基礎スコア上位
4. **地元おすすめTOP10（10件）**: 推定市区町村の基礎スコア上位
5. **お得・特典求人（5件）**: 特典スコア（feature_codes解析）上位
6. **新着求人（5件）**: 過去1週間以内に投稿された求人＋スコア上位

### 6.2 実装クラス

```python
class JobSelectionEngine:
    """
    40件選定エンジン
    データソース: Jobs, JobEnrichment, UserProfiles, UserActions
    """

    def __init__(self, user, jobs_df, scores_df, area_stats):
        self.user = user
        self.jobs_df = jobs_df
        self.scores_df = scores_df
        self.area_stats = area_stats
        self.selected_job_ids = set()

    def select_40_jobs(self):
        """メイン選定ロジック"""
        selections = {}

        selections['editorial_popular'] = self.select_editorial_popular(5)
        selections['personalized_top5'] = self.select_personalized_top5(5)
        selections['area_top10'] = self.select_area_recommendations(10)
        selections['local_top10'] = self.select_local_recommendations(10)
        selections['special_benefits'] = self.select_special_benefits(5)
        selections['new_arrivals'] = self.select_new_arrivals(5)

        # 不足分を補充
        total_selected = sum(len(jobs) for jobs in selections.values())
        if total_selected < 40:
            shortage = 40 - total_selected
            selections['additional'] = self.select_additional_jobs(shortage)

        return selections

    def select_editorial_popular(self, count):
        """編集部おすすめ: fee × 応募クリック数"""
        user_location = self.estimate_user_location()

        candidates = self.jobs_df[
            ~self.jobs_df['job_id'].isin(self.selected_job_ids)
        ].copy()

        # 編集部おすすめスコアを計算
        candidates['editorial_score'] = candidates.apply(
            lambda job: calculate_editorial_popularity_score(job, user_location),
            axis=1
        )

        # スコア順でソート
        candidates = candidates.nlargest(count * 3, 'editorial_score')

        selected = self.apply_diversity_filter(candidates, count)
        self.selected_job_ids.update(selected['job_id'])

        return selected

    def select_personalized_top5(self, count):
        """TOP5: パーソナライズスコアの上位5件（2週間応募企業を除外）"""
        recent_applications = self.get_recent_applications(days=14)
        excluded_endcl_cds = set(recent_applications['endcl_cd'])

        candidates = self.scores_df[
            (self.scores_df['user_id'] == self.user.id) &
            (~self.scores_df['job_id'].isin(self.selected_job_ids))
        ]

        # 2週間以内応募企業を除外
        candidates = candidates[
            ~candidates['endcl_cd'].isin(excluded_endcl_cds)
        ]

        candidates['weighted_score'] = candidates.apply(
            lambda row: row['total_score'] * get_location_weight(
                row, self.estimate_user_location()
            ),
            axis=1
        )

        candidates = candidates.nlargest(30, 'weighted_score')
        selected = self.apply_diversity_filter(candidates, count)
        self.selected_job_ids.update(selected['job_id'])

        return selected
```

## 7. メール件名生成AI (GPT-5 nano)

### 7.1 API設定

```python
# GPT-5 nano 設定（参考文面を活用した学習付き）
AI_CONFIG = {
    'model': 'gpt-5-nano',
    'api_endpoint': 'https://api.openai.com/v1/chat/completions',
    'api_key_location': 'OPENAI_API_KEY',  # 環境変数で管理
    'max_tokens': 60,  # 件名は短いので60トークンで十分
    'temperature': 0.7,  # 適度な創造性（0.7）
    'top_p': 0.9,
    'frequency_penalty': 0.3,  # 繰り返しを避ける
    'presence_penalty': 0.2
}
```

### 7.2 件名生成フロー

```python
def generate_email_subject(user_data, job_selections):
    """
    GPT-5 nanoを使用してメール件名を生成
    データソース: Users, DailyJobPicks（選定済み求人）
    """
    import openai
    import os

    openai.api_key = os.getenv('OPENAI_API_KEY')

    try:
        context = prepare_subject_context(user_data, job_selections)
        prompt = build_subject_prompt(context)

        response = openai.ChatCompletion.create(
            model=AI_CONFIG['model'],
            messages=[
                {"role": "system", "content": "あなたは開封率の高いメール件名を作成する専門家です。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=AI_CONFIG['max_tokens'],
            temperature=AI_CONFIG['temperature'],
            top_p=AI_CONFIG['top_p'],
            frequency_penalty=AI_CONFIG['frequency_penalty'],
            presence_penalty=AI_CONFIG['presence_penalty']
        )

        subject = response.choices[0].message.content.strip()

        # 件名の検証
        if validate_subject(subject):
            return subject
        else:
            return generate_fallback_subject(context)

    except Exception as e:
        logger.error(f"GPT-5 nano エラー: {e}")
        return generate_fallback_subject(context)
```

## 8. 実装優先順位とファイル構成

### 8.1 実装優先順位

1. **Phase 1: 基礎インフラ**（優先度: 最高）
   - `src/backend/app/services/scoring/base_score.py`
   - `src/backend/app/services/scoring/utils.py`

2. **Phase 2: スコア計算エンジン**（優先度: 高）
   - `src/backend/app/services/scoring/seo_score.py`
   - `src/backend/app/services/scoring/personalized_score.py`
   - `src/backend/app/services/scoring/score_aggregator.py`

3. **Phase 3: 選定アルゴリズム**（優先度: 高）
   - `src/backend/app/services/job_selection/selection_engine.py`
   - `src/backend/app/services/job_selection/section_selectors.py`

4. **Phase 4: AI統合**（優先度: 中）
   - `src/backend/app/services/ai/email_subject_generator.py`
   - `src/backend/app/services/ai/gpt_client.py`

5. **Phase 5: 最適化・テスト**（優先度: 中）
   - `tests/test_scoring_algorithms.py`
   - `src/backend/app/services/scoring/performance_optimizer.py`

### 8.2 推奨ファイル構成

```
src/backend/app/services/
├── scoring/
│   ├── __init__.py
│   ├── base_score.py           # 基礎スコア計算
│   ├── seo_score.py            # SEOスコア計算
│   ├── personalized_score.py   # パーソナライズスコア計算
│   ├── score_aggregator.py     # 総合スコア統合
│   └── utils.py                # 共通ユーティリティ
├── job_selection/
│   ├── __init__.py
│   ├── selection_engine.py     # メイン選定エンジン
│   ├── section_selectors.py    # セクション別選定ロジック
│   └── diversity_filter.py     # 多様性フィルター
├── ai/
│   ├── __init__.py
│   ├── email_subject_generator.py  # GPT-5 nano件名生成
│   └── gpt_client.py           # OpenAI APIクライアント
└── user_profiling/
    ├── __init__.py
    ├── profile_builder.py      # プロファイル構築
    └── preference_analyzer.py  # 嗜好分析
```

## 9. 仕様の矛盾・不整合の確認結果

### 9.1 発見された不整合

1. **データモデルの不整合なし**: `src/backend/app/models/` の定義と `answers.md` のスコア計算仕様は整合している

2. **キーワードテーブル**: `SemrushKeywords` と `KeywordScoring` の構造は仕様に適合

3. **ユーザープロファイル**: `UserProfiles` の集計データ形式は仕様通り実装可能

### 9.2 注意事項

1. **GPT-5 nano**: 現在未リリースのため、実装時は `gpt-4o-mini` や `gpt-3.5-turbo` で代替実装
2. **fee フィールド**: Jobs モデルで定義済み、500円以下フィルターの実装が必要
3. **並列処理**: バッチ処理時の1万ユーザー×10万求人の計算負荷に要注意

## 10. 次のステップ

1. **基礎スコア計算関数の実装**: `base_score.py` から開始
2. **ユニットテストの整備**: 各スコア計算の正確性検証
3. **パフォーマンステスト**: 40万件マッチング処理の2時間目標達成確認
4. **A/Bテスト準備**: 件名生成とスコア重み付けの最適化

この仕様に基づいて、段階的に実装を進めてください。