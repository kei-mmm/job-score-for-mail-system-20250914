# データモデル定義: バイト求人マッチングシステム

**作成日**: 2025-09-15
**更新日**: 2025-09-17（ERダイアグラム v2.0準拠）
**データベース**: Supabase (PostgreSQL 15)
**スキーマバージョン**: 2.0.0

## 1. エンティティ関係図（ER図）概要

ERダイアグラム `20250904_er_complete_v2.0.mmd` に完全準拠した設計

## 2. コアエンティティ（ERダイアグラム準拠）

### 2.1 jobs（求人マスターデータ）
**説明**: 10万件の求人マスターデータ（200+フィールド）

```sql
CREATE TABLE jobs (
    job_id BIGINT PRIMARY KEY,
    import_from VARCHAR(50),
    client_cd VARCHAR(20),
    endcl_cd VARCHAR(20),
    application_cd VARCHAR(50),
    application_name TEXT,
    simple_application_name TEXT,
    company_name VARCHAR(255),
    company_kana VARCHAR(255),

    -- 職種分類（3段階）
    occupation_cd1 INTEGER,
    occupation_cd2 INTEGER,
    occupation_cd3 INTEGER,

    -- 仕事内容
    job_contents TEXT,
    job_contents_detail TEXT,

    -- 給与情報
    salary TEXT,
    salary_type_cd INTEGER REFERENCES salary_type_master(salary_type_cd),
    min_salary INTEGER,
    max_salary INTEGER,

    -- 年齢条件
    age VARCHAR(100),
    max_age_cd INTEGER,
    min_age_cd INTEGER,
    max_age INTEGER,
    min_age INTEGER,

    -- 場所情報
    area TEXT,
    area_address TEXT,
    pref_cd INTEGER REFERENCES prefecture_master(pref_cd),
    city_cd INTEGER REFERENCES city_master(city_cd),

    -- 勤務時間
    hours TEXT,
    hours_range TEXT,

    -- 交通アクセス
    area_eki TEXT,
    ensen_block_cd INTEGER,
    route_cd INTEGER,
    station_cd INTEGER,
    traffic TEXT,
    route_name VARCHAR(100),
    line_name VARCHAR(100),
    station_prefecture VARCHAR(20),
    station_name VARCHAR(100),
    station_name_eki VARCHAR(100),
    station_lon DECIMAL(11, 8),
    station_lat DECIMAL(10, 8),

    -- 雇用形態
    employment_type VARCHAR(50),
    employment_type_cd INTEGER REFERENCES employment_type_master(employment_type_cd),
    employment_term_cd INTEGER,

    -- 企業情報
    business TEXT,
    welfare TEXT,
    endcl_name VARCHAR(255),

    -- 応募条件
    requirement TEXT,
    requirement_way VARCHAR(100),

    -- URL・リンク
    url TEXT,
    transfer_url TEXT,

    -- 期間
    start_at TIMESTAMPTZ,
    end_at TIMESTAMPTZ,

    -- 位置情報
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_correct_coordinate BOOLEAN,

    -- フラグ
    inexperience_flg BOOLEAN,
    not_all_requirement_flg BOOLEAN,
    requirement_flg BOOLEAN,
    mapping_hide BOOLEAN,
    disp_flg BOOLEAN,
    mod_flg BOOLEAN,
    link_indeed_flg BOOLEAN,
    del_flg BOOLEAN,
    is_delivery BOOLEAN,

    -- スコア・評価
    score INTEGER,
    score_factor TEXT,

    -- 職種・特徴
    occupation_text VARCHAR(200),
    occupation_original VARCHAR(200),
    feature_codes TEXT,
    special_edition_cd VARCHAR(100),
    hidden_word TEXT,
    free_search_word TEXT,

    -- 画像情報（5つまで）
    image1_file VARCHAR(255),
    image1_caption TEXT,
    image1_category_cd INTEGER,
    image2_file VARCHAR(255),
    image2_caption TEXT,
    image2_category_cd INTEGER,
    image3_file VARCHAR(255),
    image3_caption TEXT,
    image3_category_cd INTEGER,
    image4_file VARCHAR(255),
    image4_caption TEXT,
    image4_category_cd INTEGER,
    image5_file VARCHAR(255),
    image5_caption TEXT,
    image5_category_cd INTEGER,

    -- 連絡先情報
    contact_name VARCHAR(100),
    contact_zip_code VARCHAR(10),
    contact_address TEXT,
    contact_tel VARCHAR(20),
    contact_fax VARCHAR(20),
    contact_email VARCHAR(100),
    contacta_other TEXT,

    -- 自由項目（10個）
    free1_title VARCHAR(100),
    free1_contents TEXT,
    free2_title VARCHAR(100),
    free2_contents TEXT,
    free3_title VARCHAR(100),
    free3_contents TEXT,
    free4_title VARCHAR(100),
    free4_contents TEXT,
    free5_title VARCHAR(100),
    free5_contents TEXT,
    free6_title VARCHAR(100),
    free6_contents TEXT,
    free7_title VARCHAR(100),
    free7_contents TEXT,
    free8_title VARCHAR(100),
    free8_contents TEXT,
    free9_title VARCHAR(100),
    free9_contents TEXT,
    free10_title VARCHAR(100),
    free10_contents TEXT,

    -- その他
    iwaikin INTEGER,
    fee INTEGER,
    work_code VARCHAR(50),
    reserve1 VARCHAR(100),
    reserve2 VARCHAR(100),
    reserve3 VARCHAR(100),
    reserve4 VARCHAR(100),
    reserve5 VARCHAR(100),

    -- タイムスタンプ
    reg_date TIMESTAMPTZ,
    mod_date TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 2.2 jobs_match_raw（求人マッチング用データ）
**説明**: マッチング処理用の軽量化された求人データ

```sql
CREATE TABLE jobs_match_raw (
    job_id BIGINT PRIMARY KEY REFERENCES jobs(job_id),
    client_cd VARCHAR(20),
    endcl_cd VARCHAR(20),
    occupation_cd1 INTEGER,
    occupation_cd2 INTEGER,
    occupation_cd3 INTEGER,
    salary_type_cd INTEGER,
    min_salary INTEGER,
    max_salary INTEGER,
    pref_cd INTEGER,
    city_cd INTEGER,
    station_cd INTEGER,
    employment_type_cd INTEGER,
    end_at TIMESTAMPTZ,
    score INTEGER,
    fee INTEGER,
    is_delivery BOOLEAN,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 2.3 jobs_contents_raw（求人表示用データ）
**説明**: メール・画面表示用の求人情報

```sql
CREATE TABLE jobs_contents_raw (
    job_id BIGINT PRIMARY KEY REFERENCES jobs(job_id),
    application_name TEXT,
    company_name VARCHAR(255),
    salary TEXT,
    hours TEXT,
    endcl_name VARCHAR(255)
);
```

### 2.4 users（ユーザー情報）
**説明**: 1万人のユーザーマスターデータ

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    age_range VARCHAR(20),
    gender VARCHAR(10),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 2.5 user_actions（ユーザー行動履歴）
**説明**: 応募、クリック、メール開封などの行動ログ

```sql
CREATE TABLE user_actions (
    action_id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(user_id),
    job_id BIGINT REFERENCES jobs(job_id),
    action_type VARCHAR(50) NOT NULL,
    source_queue_id UUID REFERENCES daily_email_queue(queue_id),
    source_type VARCHAR(50),
    source_metadata JSONB,

    -- 求人情報のスナップショット
    pref_cd INTEGER,
    city_cd INTEGER,
    occupation_cd1 INTEGER,
    occupation_cd2 INTEGER,
    occupation_cd3 INTEGER,
    jobtype_detail INTEGER,
    employment_type_cd INTEGER,
    salary_type_cd INTEGER,
    min_salary INTEGER,
    max_salary INTEGER,
    station_cd INTEGER,
    feature_codes TEXT,
    endcl_cd VARCHAR(20),
    fee INTEGER,

    action_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    context JSONB
);
```

### 2.6 user_profiles（ユーザープロファイル）
**説明**: user_actionsから集計生成される行動プロファイル

```sql
CREATE TABLE user_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(user_id),

    -- 応募データの集計（カウント形式）
    applied_pref_cds TEXT,
    applied_city_cds TEXT,
    applied_occupation_cd1s TEXT,
    applied_occupation_cd2s TEXT,
    applied_occupation_cd3s TEXT,
    applied_jobtype_details TEXT,
    applied_employment_type_cds TEXT,
    applied_salary_type_cds TEXT,
    applied_salary_stats JSONB,
    applied_station_cds TEXT,
    applied_feature_codes TEXT,
    applied_endcl_cds TEXT,

    -- 統計データ
    total_applications INTEGER DEFAULT 0,
    avg_applied_score DECIMAL(10, 2),
    avg_applied_fee DECIMAL(10, 2),

    -- タイムスタンプ
    first_application_at TIMESTAMPTZ,
    last_application_at TIMESTAMPTZ,
    profile_updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

## 3. 処理系エンティティ

### 3.1 semrush_keywords（SEOキーワードマスター）
```sql
CREATE TABLE semrush_keywords (
    keyword_id SERIAL PRIMARY KEY,
    keyword TEXT UNIQUE NOT NULL,
    intent TEXT,
    volume INTEGER,
    keyword_difficulty DECIMAL(5, 2),
    cpc_usd DECIMAL(10, 2),
    serp_features TEXT,
    potential_traffic INTEGER,
    personal_keyword_difficulty INTEGER,
    positions TEXT,
    imported_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 keyword_scoring（キーワードスコアリング）
```sql
CREATE TABLE keyword_scoring (
    scoring_id SERIAL PRIMARY KEY,
    keyword_id INTEGER REFERENCES semrush_keywords(keyword_id),
    processed_keyword TEXT,
    expanded_keywords TEXT[],
    base_score INTEGER,
    weight_factor DECIMAL(5, 2),
    scoring_rules JSONB,
    llm_analysis TEXT,
    processed_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 3.3 job_enrichment（求人拡張情報）
```sql
CREATE TABLE job_enrichment (
    job_id BIGINT PRIMARY KEY REFERENCES jobs(job_id),
    score INTEGER,
    keyword_matches JSONB,
    needs_categories TEXT[],
    occupation_category VARCHAR(10),
    jobtype_detail INTEGER,
    score_details JSONB,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 3.4 user_job_mapping（ユーザー求人マッピング）
```sql
CREATE TABLE user_job_mapping (
    mapping_id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(user_id),
    job_id BIGINT REFERENCES jobs(job_id),
    mapping_date DATE,
    personalized_score INTEGER,
    rank_in_user INTEGER,
    is_selected BOOLEAN,
    pick_id UUID REFERENCES daily_job_picks(pick_id),
    selection_reason VARCHAR(100),
    match_details JSONB,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 3.5 needs_category_master（ニーズカテゴリマスター）
```sql
CREATE TABLE needs_category_master (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(100) UNIQUE NOT NULL,
    matching_type VARCHAR(50),
    matching_value TEXT,
    priority INTEGER,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
```

### 3.6 daily_job_picks（日次求人選定）
```sql
CREATE TABLE daily_job_picks (
    pick_id UUID PRIMARY KEY,
    job_id BIGINT REFERENCES jobs(job_id),
    pick_date DATE,
    client_cd VARCHAR(20),
    endcl_cd VARCHAR(20),
    application_name TEXT,
    company_name VARCHAR(255),
    salary TEXT,
    hours TEXT,
    pref_cd INTEGER,
    city_cd INTEGER,
    station_cd INTEGER,
    end_at TIMESTAMPTZ,
    needs_category VARCHAR(100),
    occupation_category VARCHAR(10),
    jobtype_detail INTEGER,
    keyword_id INTEGER REFERENCES semrush_keywords(keyword_id),
    job_score INTEGER,

    -- メール生成フィールド
    email_title TEXT,
    email_main_points TEXT,
    email_special_benefit TEXT,
    email_url TEXT,
    email_metadata JSONB,

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(job_id, pick_date)
);
```

### 3.7 daily_email_queue（メール配信キュー）
```sql
CREATE TABLE daily_email_queue (
    queue_id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(user_id),
    delivery_date DATE,
    user_name VARCHAR(100),
    user_location VARCHAR(200),
    email_subject TEXT,
    email_catchphrase TEXT,
    email_intro TEXT,
    top5_jobs JSONB,
    area_top10_jobs JSONB,
    local_top10_jobs JSONB,
    special_jobs JSONB,
    total_job_count INTEGER,
    mypage_url TEXT,
    unsubscribe_url TEXT,
    delivery_status VARCHAR(20) DEFAULT 'pending',
    scheduled_at TIMESTAMPTZ,
    sent_at TIMESTAMPTZ,
    delivery_metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(user_id, delivery_date)
);
```

## 4. マスターデータ

### 4.1 prefecture_master（都道府県マスター）
```sql
CREATE TABLE prefecture_master (
    pref_cd INTEGER PRIMARY KEY,
    url_segment VARCHAR(50),
    name VARCHAR(10) NOT NULL,
    region VARCHAR(20),
    category_id INTEGER
);
```

### 4.2 city_master（市区町村マスター）
```sql
CREATE TABLE city_master (
    city_cd INTEGER PRIMARY KEY,
    pref_cd INTEGER REFERENCES prefecture_master(pref_cd),
    pref_name VARCHAR(10),
    name VARCHAR(50) NOT NULL,
    name_with_gun VARCHAR(50),
    kana VARCHAR(100),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_conflicted_name BOOLEAN,
    is_special_city BOOLEAN,
    is_special_city_top BOOLEAN,
    special_city_top_city_cd INTEGER
);
```

### 4.3 adjacent_cities（隣接市区町村）
```sql
CREATE TABLE adjacent_cities (
    city_cd INTEGER REFERENCES city_master(city_cd),
    adjacent_city_cd INTEGER REFERENCES city_master(city_cd),
    distance_km DECIMAL(5, 2),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (city_cd, adjacent_city_cd)
);
```

### 4.4 occupation_master（職種マスター）
```sql
CREATE TABLE occupation_master (
    occupation_cd1 INTEGER,
    occupation_cd2 INTEGER,
    occupation_cd3 INTEGER,
    occupation_name VARCHAR(100) NOT NULL,
    jobtype_detail INTEGER,
    jobtype_detail_name VARCHAR(100),

    PRIMARY KEY (occupation_cd1, occupation_cd2, occupation_cd3)
);
```

### 4.5 employment_type_master（雇用形態マスター）
```sql
CREATE TABLE employment_type_master (
    employment_type_cd INTEGER PRIMARY KEY,
    group_cd VARCHAR(20),
    json_ld_type VARCHAR(50),
    name VARCHAR(50) NOT NULL
);
```

### 4.6 salary_type_master（給与タイプマスター）
```sql
CREATE TABLE salary_type_master (
    salary_type_cd INTEGER PRIMARY KEY,
    json_ld_type VARCHAR(50),
    name VARCHAR(50) NOT NULL
);
```

### 4.7 feature_master（特徴マスター）
```sql
CREATE TABLE feature_master (
    feature_cd INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    group_name VARCHAR(100),
    is_enabled BOOLEAN DEFAULT TRUE,
    match_keywords TEXT,
    ng_keywords TEXT
);
```

## 5. インデックス設計

```sql
-- jobs関連
CREATE INDEX idx_jobs_location ON jobs(pref_cd, city_cd, is_delivery);
CREATE INDEX idx_jobs_category ON jobs(occupation_cd1, occupation_cd2, employment_type_cd);
CREATE INDEX idx_jobs_endcl ON jobs(endcl_cd, end_at);
CREATE INDEX idx_jobs_active ON jobs(is_delivery, end_at);

-- user_actions関連
CREATE INDEX idx_user_actions_user ON user_actions(user_id, action_date);
CREATE INDEX idx_user_actions_job ON user_actions(job_id, action_type);

-- user_job_mapping関連
CREATE INDEX idx_mapping_user_date ON user_job_mapping(user_id, mapping_date, rank_in_user);
CREATE INDEX idx_mapping_score ON user_job_mapping(mapping_date, personalized_score DESC);

-- daily_email_queue関連
CREATE INDEX idx_email_queue_status ON daily_email_queue(delivery_status, scheduled_at);
```

## 6. 主要制約とルール

### 6.1 データ整合性
- 各ユーザーの daily_job_picks は日次で40件
- user_job_mapping のスコアは 0-200000 の範囲
- job_enrichment は jobs.is_delivery=true の場合のみ存在

### 6.2 ビジネスルール
- 同じ求人を同じユーザーに連続3日以上推薦しない
- 期限切れ求人（end_at < today）は除外
- 非アクティブユーザーには配信しない
- 2週間以内に応募した企業（endcl_cd）は推薦から除外

### 6.3 パフォーマンス要件
- jobs_match_raw: マッチング処理用の軽量テーブル
- jobs_contents_raw: 表示用の軽量テーブル
- 日次バッチ: 40万件のマッチング処理を2時間以内で完了

## 7. データ保持期間
- user_actions: 6ヶ月
- user_job_mapping: 1ヶ月
- daily_email_queue: 7日
- daily_job_picks: 30日

このデータモデルは ERダイアグラム `20250904_er_complete_v2.0.mmd` に完全準拠しており、
実装時はこの構造に従って開発を進めてください。