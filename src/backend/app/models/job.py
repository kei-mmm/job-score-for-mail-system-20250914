"""
求人関連モデル
求人、求人マッチ、求人コンテンツ
"""

from sqlalchemy import Column, String, Text, Integer, Decimal, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base

class Jobs(Base):
    """求人"""
    __tablename__ = "jobs"

    job_id = Column(Integer, primary_key=True, comment="求人ID")
    import_from = Column(String(50), comment="インポート元")
    client_cd = Column(String(50), comment="クライアントコード")
    endcl_cd = Column(String(50), comment="エンドクライアントコード")
    application_cd = Column(String(50), comment="応募コード")
    application_name = Column(Text, comment="求人タイトル")
    company_name = Column(String(255), comment="企業名")
    company_kana = Column(String(255), comment="企業名カナ")
    occupation_cd1 = Column(Integer, comment="職種大分類コード")
    occupation_cd2 = Column(Integer, comment="職種中分類コード")
    occupation_cd3 = Column(Integer, comment="職種小分類コード")
    job_contents = Column(Text, comment="仕事内容")
    job_contents_detail = Column(Text, comment="仕事内容詳細")
    salary = Column(Text, comment="給与表示テキスト")
    salary_type_cd = Column(Integer, ForeignKey("salary_type_master.salary_type_cd"), comment="給与タイプコード")
    min_salary = Column(Integer, comment="最低給与額")
    max_salary = Column(Integer, comment="最高給与額")
    age = Column(String(100), comment="年齢条件")
    max_age_cd = Column(Integer, comment="最高年齢コード")
    min_age_cd = Column(Integer, comment="最低年齢コード")
    max_age = Column(Integer, comment="最高年齢")
    min_age = Column(Integer, comment="最低年齢")
    area = Column(String(255), comment="エリア")
    area_address = Column(String(255), comment="住所詳細")
    pref_cd = Column(Integer, ForeignKey("prefecture_master.pref_cd"), comment="都道府県コード")
    city_cd = Column(Integer, ForeignKey("city_master.city_cd"), comment="市区町村コード")
    hours = Column(Text, comment="勤務時間")
    area_eki = Column(String(255), comment="最寄駅情報")
    ensen_block_cd = Column(Integer, comment="沿線ブロックコード")
    route_cd = Column(Integer, comment="路線コード")
    station_cd = Column(Integer, comment="駅コード")
    business = Column(Text, comment="事業内容")
    traffic = Column(Text, comment="交通・アクセス")
    employment_type = Column(String(50), comment="雇用形態表示")
    employment_type_cd = Column(Integer, ForeignKey("employment_type_master.employment_type_cd"), comment="雇用形態コード")
    welfare = Column(Text, comment="待遇・福利厚生")
    requirement_way = Column(String(255), comment="応募方法")
    requirement = Column(Text, comment="応募資格・条件")
    special_edition_cd = Column(String(100), comment="特別企画コード")
    url = Column(Text, comment="求人URL")
    transfer_url = Column(Text, comment="転送URL")
    employment_term_cd = Column(Integer, comment="雇用期間コード")
    start_at = Column(DateTime(timezone=True), comment="掲載開始日時")
    end_at = Column(DateTime(timezone=True), comment="掲載終了日時")
    latitude = Column(Decimal(10, 8), comment="緯度")
    longitude = Column(Decimal(11, 8), comment="経度")
    is_correct_coordinate = Column(Boolean, comment="座標正確性フラグ")
    inexperience_flg = Column(Boolean, comment="未経験歓迎フラグ")
    hours_range = Column(Text, comment="勤務時間範囲")
    route_name = Column(String(100), comment="路線名")
    line_name = Column(String(100), comment="線名")
    station_prefecture = Column(String(50), comment="駅所在都道府県")
    station_name = Column(String(100), comment="駅名")
    station_name_eki = Column(String(100), comment="駅名（表示用）")
    station_lon = Column(Decimal(11, 8), comment="駅経度")
    station_lat = Column(Decimal(10, 8), comment="駅緯度")
    occupation_text = Column(String(255), comment="職種テキスト")
    simple_application_name = Column(Text, comment="簡潔な求人タイトル")
    score = Column(Integer, comment="求人スコア")
    occupation_original = Column(String(255), comment="元職種情報")
    not_all_requirement_flg = Column(Boolean, comment="全条件不一致フラグ")
    hidden_word = Column(Text, comment="非表示ワード")
    endcl_name = Column(String(255), comment="エンドクライアント名")
    free_search_word = Column(Text, comment="フリー検索ワード")
    iwaikin = Column(Integer, comment="祝い金")
    reserve1 = Column(String(255), comment="予備項目1")
    reserve2 = Column(String(255), comment="予備項目2")
    reserve3 = Column(String(255), comment="予備項目3")
    reserve4 = Column(String(255), comment="予備項目4")
    reserve5 = Column(String(255), comment="予備項目5")
    fee = Column(Integer, comment="手数料")
    is_delivery = Column(Boolean, comment="配信対象フラグ")
    score_factor = Column(Text, comment="スコア要因")
    feature_codes = Column(String(500), comment="特徴コード")

    # 画像関連
    image1_file = Column(String(255), comment="画像1ファイル")
    image1_caption = Column(String(255), comment="画像1キャプション")
    image1_category_cd = Column(Integer, comment="画像1カテゴリコード")
    image2_file = Column(String(255), comment="画像2ファイル")
    image2_caption = Column(String(255), comment="画像2キャプション")
    image2_category_cd = Column(Integer, comment="画像2カテゴリコード")
    image3_file = Column(String(255), comment="画像3ファイル")
    image3_caption = Column(String(255), comment="画像3キャプション")
    image3_category_cd = Column(Integer, comment="画像3カテゴリコード")
    image4_file = Column(String(255), comment="画像4ファイル")
    image4_caption = Column(String(255), comment="画像4キャプション")
    image4_category_cd = Column(Integer, comment="画像4カテゴリコード")
    image5_file = Column(String(255), comment="画像5ファイル")
    image5_caption = Column(String(255), comment="画像5キャプション")
    image5_category_cd = Column(Integer, comment="画像5カテゴリコード")

    # 連絡先関連
    contact_name = Column(String(255), comment="連絡先名")
    contact_zip_code = Column(String(20), comment="連絡先郵便番号")
    contact_address = Column(String(500), comment="連絡先住所")
    contact_tel = Column(String(50), comment="連絡先電話番号")
    contact_fax = Column(String(50), comment="連絡先FAX")
    contact_email = Column(String(255), comment="連絡先メール")
    contacta_other = Column(String(500), comment="その他連絡先")

    # 自由項目
    free1_title = Column(String(255), comment="自由項目1タイトル")
    free1_contents = Column(Text, comment="自由項目1内容")
    free2_title = Column(String(255), comment="自由項目2タイトル")
    free2_contents = Column(Text, comment="自由項目2内容")
    free3_title = Column(String(255), comment="自由項目3タイトル")
    free3_contents = Column(Text, comment="自由項目3内容")
    free4_title = Column(String(255), comment="自由項目4タイトル")
    free4_contents = Column(Text, comment="自由項目4内容")
    free5_title = Column(String(255), comment="自由項目5タイトル")
    free5_contents = Column(Text, comment="自由項目5内容")
    free6_title = Column(String(255), comment="自由項目6タイトル")
    free6_contents = Column(Text, comment="自由項目6内容")
    free7_title = Column(String(255), comment="自由項目7タイトル")
    free7_contents = Column(Text, comment="自由項目7内容")
    free8_title = Column(String(255), comment="自由項目8タイトル")
    free8_contents = Column(Text, comment="自由項目8内容")
    free9_title = Column(String(255), comment="自由項目9タイトル")
    free9_contents = Column(Text, comment="自由項目9内容")
    free10_title = Column(String(255), comment="自由項目10タイトル")
    free10_contents = Column(Text, comment="自由項目10内容")

    # その他フラグ
    requirement_flg = Column(Boolean, comment="応募要件フラグ")
    work_code = Column(String(50), comment="作業コード")
    mapping_hide = Column(Boolean, comment="マッピング非表示")
    disp_flg = Column(Boolean, comment="表示フラグ")
    mod_flg = Column(Boolean, comment="変更フラグ")
    link_indeed_flg = Column(Boolean, comment="Indeed連携フラグ")
    del_flg = Column(Boolean, comment="削除フラグ")
    reg_date = Column(DateTime(timezone=True), comment="登録日")
    mod_date = Column(DateTime(timezone=True), comment="変更日")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新日時")

    # リレーション
    match_raw = relationship("JobsMatchRaw", back_populates="job", uselist=False)
    contents_raw = relationship("JobsContentsRaw", back_populates="job", uselist=False)
    enrichment = relationship("JobEnrichment", back_populates="job", uselist=False)

class JobsMatchRaw(Base):
    """求人マッチ"""
    __tablename__ = "jobs_match_raw"

    job_id = Column(Integer, ForeignKey("jobs.job_id"), primary_key=True, comment="求人ID")
    client_cd = Column(String(50), comment="クライアントコード")
    endcl_cd = Column(String(50), comment="エンドクライアントコード")
    occupation_cd1 = Column(Integer, comment="職種大分類コード")
    occupation_cd2 = Column(Integer, comment="職種中分類コード")
    occupation_cd3 = Column(Integer, comment="職種小分類コード")
    salary_type_cd = Column(Integer, comment="給与タイプコード")
    min_salary = Column(Integer, comment="最低給与額")
    max_salary = Column(Integer, comment="最高給与額")
    pref_cd = Column(Integer, comment="都道府県コード")
    city_cd = Column(Integer, comment="市区町村コード")
    station_cd = Column(Integer, comment="駅コード")
    employment_type_cd = Column(Integer, comment="雇用形態コード")
    end_at = Column(DateTime(timezone=True), comment="掲載終了日時")
    score = Column(Integer, comment="求人スコア")
    fee = Column(Integer, comment="手数料")
    is_delivery = Column(Boolean, comment="配信対象フラグ")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="作成日時")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新日時")

    # リレーション
    job = relationship("Jobs", back_populates="match_raw")

class JobsContentsRaw(Base):
    """求人コンテンツ"""
    __tablename__ = "jobs_contents_raw"

    job_id = Column(Integer, ForeignKey("jobs.job_id"), primary_key=True, comment="求人ID")
    application_name = Column(Text, comment="求人タイトル")
    company_name = Column(String(255), comment="企業名")
    salary = Column(Text, comment="給与表示テキスト")
    hours = Column(Text, comment="勤務時間")
    endcl_name = Column(String(255), comment="エンドクライアント名")

    # リレーション
    job = relationship("Jobs", back_populates="contents_raw")