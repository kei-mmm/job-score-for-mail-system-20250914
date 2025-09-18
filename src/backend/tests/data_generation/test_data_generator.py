"""
テストデータ生成スクリプト
テスト設計書に基づくマスターデータ・トランザクションデータの生成
"""

import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import json
import csv
from pathlib import Path

from faker import Faker
from faker.providers import internet, person, address, company, job, lorem


# Fake data generator with Japanese locale
fake_jp = Faker('ja_JP')
fake_en = Faker('en_US')

# 日本語データ用のプロバイダを追加
fake_jp.add_provider(internet)
fake_jp.add_provider(person)
fake_jp.add_provider(address)
fake_jp.add_provider(company)
fake_jp.add_provider(job)
fake_jp.add_provider(lorem)


@dataclass
class UserTestData:
    """ユーザーテストデータ"""
    user_id: str
    email: str
    hashed_password: str
    age_range: str
    gender: str
    is_active: bool
    is_email_verified: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


@dataclass
class CompanyTestData:
    """企業テストデータ"""
    company_id: int
    company_name: str
    industry_category: str
    employee_count: str
    capital: int
    business_outline: str
    website_url: str
    status: str
    created_at: datetime
    updated_at: datetime


@dataclass
class JobTestData:
    """求人テストデータ"""
    job_id: int
    company_id: int
    title: str
    description: str
    employment_type: str
    prefecture_id: int
    city_id: int
    station_name: str
    salary_min: int
    salary_max: int
    salary_description: str
    work_hours: str
    break_time: str
    vacation_days: str
    benefits: str
    qualification_required: str
    qualification_preferred: str
    application_method: str
    selection_process: str
    contact_info: str
    occupation_id: int
    status: str
    is_featured: bool
    views_count: int
    applications_count: int
    created_at: datetime
    updated_at: datetime
    expires_at: datetime


@dataclass
class ApplicationTestData:
    """応募履歴テストデータ"""
    application_id: int
    job_id: int
    user_id: str
    cover_letter: str
    resume_url: str
    status: str
    applied_at: datetime
    created_at: datetime
    updated_at: datetime


class TestDataGenerator:
    """テストデータ生成クラス"""

    def __init__(self, output_dir: str = "test_data"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # 日本の都道府県・市区町村データ
        self.prefectures = self._load_prefecture_data()
        self.cities = self._load_city_data()

        # 職種マスターデータ
        self.occupations = self._load_occupation_data()

        # 業界カテゴリ
        self.industry_categories = [
            'IT・通信', '金融・保険', '製造業', '建設・不動産',
            '医療・福祉', '教育・学習支援', '運輸・物流',
            '卸売・小売', '飲食・宿泊', 'サービス業',
            'マスコミ・広告', 'エネルギー・インフラ'
        ]

        # 雇用形態
        self.employment_types = [
            'full_time', 'part_time', 'contract', 'temp', 'freelance'
        ]

        # 年齢層
        self.age_ranges = ['18-22', '23-27', '28-32', '33-37', '38-42', '43-47', '48-52', '53-57', '58-62', '63-67']

        # 性別
        self.genders = ['男性', '女性', 'その他']

    def _load_prefecture_data(self) -> List[Dict[str, Any]]:
        """都道府県データの読み込み"""
        return [
            {"prefecture_id": i+1, "prefecture_name": pref, "region": region}
            for i, (pref, region) in enumerate([
                ("北海道", "北海道"), ("青森県", "東北"), ("岩手県", "東北"), ("宮城県", "東北"),
                ("秋田県", "東北"), ("山形県", "東北"), ("福島県", "東北"), ("茨城県", "関東"),
                ("栃木県", "関東"), ("群馬県", "関東"), ("埼玉県", "関東"), ("千葉県", "関東"),
                ("東京都", "関東"), ("神奈川県", "関東"), ("新潟県", "中部"), ("富山県", "中部"),
                ("石川県", "中部"), ("福井県", "中部"), ("山梨県", "中部"), ("長野県", "中部"),
                ("岐阜県", "中部"), ("静岡県", "中部"), ("愛知県", "中部"), ("三重県", "関西"),
                ("滋賀県", "関西"), ("京都府", "関西"), ("大阪府", "関西"), ("兵庫県", "関西"),
                ("奈良県", "関西"), ("和歌山県", "関西"), ("鳥取県", "中国"), ("島根県", "中国"),
                ("岡山県", "中国"), ("広島県", "中国"), ("山口県", "中国"), ("徳島県", "四国"),
                ("香川県", "四国"), ("愛媛県", "四国"), ("高知県", "四国"), ("福岡県", "九州"),
                ("佐賀県", "九州"), ("長崎県", "九州"), ("熊本県", "九州"), ("大分県", "九州"),
                ("宮崎県", "九州"), ("鹿児島県", "九州"), ("沖縄県", "九州")
            ])
        ]

    def _load_city_data(self) -> List[Dict[str, Any]]:
        """市区町村データの生成（主要都市）"""
        cities = []
        city_id = 1

        # 主要都市のサンプルデータ
        major_cities = {
            13: ["千代田区", "中央区", "港区", "新宿区", "文京区", "台東区", "墨田区", "江東区",
                 "品川区", "目黒区", "大田区", "世田谷区", "渋谷区", "中野区", "杉並区"],
            14: ["横浜市中区", "横浜市西区", "横浜市南区", "川崎市川崎区", "相模原市中央区"],
            27: ["大阪市北区", "大阪市中央区", "大阪市西区", "堺市堺区", "東大阪市"],
            23: ["名古屋市中区", "名古屋市東区", "名古屋市西区", "豊田市", "岡崎市"],
            40: ["福岡市中央区", "福岡市博多区", "北九州市小倉北区", "久留米市"]
        }

        for prefecture_id, city_names in major_cities.items():
            for city_name in city_names:
                cities.append({
                    "city_id": city_id,
                    "prefecture_id": prefecture_id,
                    "city_name": city_name,
                    "population": random.randint(50000, 3000000),
                    "created_at": datetime.now(),
                    "updated_at": datetime.now()
                })
                city_id += 1

        # その他の都道府県にも主要都市を追加
        for prefecture in self.prefectures:
            if prefecture["prefecture_id"] not in major_cities:
                # 県庁所在地など主要都市を1-3個追加
                for i in range(random.randint(1, 3)):
                    city_name = f"{prefecture['prefecture_name'][:-1]}市"
                    if i > 0:
                        city_name = f"{fake_jp.city()}"

                    cities.append({
                        "city_id": city_id,
                        "prefecture_id": prefecture["prefecture_id"],
                        "city_name": city_name,
                        "population": random.randint(30000, 500000),
                        "created_at": datetime.now(),
                        "updated_at": datetime.now()
                    })
                    city_id += 1

        return cities

    def _load_occupation_data(self) -> List[Dict[str, Any]]:
        """職種マスターデータの生成"""
        occupation_categories = [
            {
                "category": "飲食・フード",
                "jobs": ["ホールスタッフ", "キッチンスタッフ", "バリスタ", "調理師", "配膳スタッフ",
                        "デリバリースタッフ", "店長候補", "カフェスタッフ", "居酒屋スタッフ"]
            },
            {
                "category": "販売・接客",
                "jobs": ["販売員", "レジスタッフ", "アパレル販売", "携帯電話販売", "化粧品販売",
                        "家電販売", "書店スタッフ", "コンビニスタッフ", "ガソリンスタンド"]
            },
            {
                "category": "軽作業・物流",
                "jobs": ["倉庫内作業", "仕分け作業", "梱包作業", "配送ドライバー", "引越しスタッフ",
                        "清掃スタッフ", "警備員", "工場作業員", "データ入力"]
            },
            {
                "category": "事務・オフィス",
                "jobs": ["一般事務", "受付", "コールセンター", "データ入力", "経理事務",
                        "営業事務", "総務", "人事", "秘書"]
            },
            {
                "category": "教育・保育",
                "jobs": ["塾講師", "家庭教師", "保育士", "学童指導員", "習い事講師",
                        "図書館司書", "学校事務", "カウンセラー"]
            },
            {
                "category": "IT・技術",
                "jobs": ["Webエンジニア", "システムエンジニア", "プログラマー", "Webデザイナー",
                        "データアナリスト", "ITサポート", "テスター", "インフラエンジニア"]
            },
            {
                "category": "医療・介護",
                "jobs": ["看護師", "介護士", "医療事務", "薬剤師", "リハビリ助手",
                        "歯科助手", "病院清掃", "医療機器メンテナンス"]
            },
            {
                "category": "イベント・エンタメ",
                "jobs": ["イベントスタッフ", "コンサートスタッフ", "映画館スタッフ", "遊園地スタッフ",
                        "結婚式場スタッフ", "撮影助手", "音響スタッフ", "照明スタッフ"]
            }
        ]

        occupations = []
        occupation_id = 1

        for category in occupation_categories:
            for job_title in category["jobs"]:
                occupations.append({
                    "occupation_id": occupation_id,
                    "occupation_name": job_title,
                    "category": category["category"],
                    "description": f"{job_title}の業務を行います。",
                    "required_skills": self._generate_required_skills(job_title),
                    "created_at": datetime.now(),
                    "updated_at": datetime.now()
                })
                occupation_id += 1

        return occupations

    def _generate_required_skills(self, job_title: str) -> List[str]:
        """職種に応じた必要スキルを生成"""
        skill_mapping = {
            "Webエンジニア": ["HTML/CSS", "JavaScript", "Python", "React", "Git"],
            "システムエンジニア": ["Java", "データベース", "設計書作成", "要件定義"],
            "データアナリスト": ["Python", "SQL", "統計学", "機械学習", "Tableau"],
            "塾講師": ["指導力", "コミュニケーション能力", "教科専門知識"],
            "販売員": ["接客スキル", "商品知識", "レジ操作", "在庫管理"],
            "調理師": ["調理技術", "食材知識", "衛生管理", "メニュー開発"]
        }

        return skill_mapping.get(job_title, ["基本的なコミュニケーション能力", "責任感"])

    def generate_users(self, count: int = 1000) -> List[UserTestData]:
        """ユーザーテストデータ生成"""
        users = []

        # ユーザー分類別の生成
        user_categories = [
            {"category": "新規ユーザー", "count": int(count * 0.2), "active_rate": 0.8},
            {"category": "アクティブユーザー", "count": int(count * 0.5), "active_rate": 0.95},
            {"category": "休眠ユーザー", "count": int(count * 0.2), "active_rate": 0.3},
            {"category": "ヘビーユーザー", "count": int(count * 0.1), "active_rate": 1.0}
        ]

        user_id_counter = 1

        for category in user_categories:
            for _ in range(category["count"]):
                # 登録日時を分散
                days_ago = random.randint(1, 730)  # 最大2年前
                created_at = datetime.now() - timedelta(days=days_ago)

                # 最後のログイン時間
                last_login = None
                if category["category"] == "アクティブユーザー":
                    last_login = datetime.now() - timedelta(days=random.randint(0, 7))
                elif category["category"] == "休眠ユーザー":
                    last_login = datetime.now() - timedelta(days=random.randint(90, 365))
                elif category["category"] == "ヘビーユーザー":
                    last_login = datetime.now() - timedelta(hours=random.randint(1, 24))

                user = UserTestData(
                    user_id=str(uuid.uuid4()),
                    email=fake_jp.email(),
                    hashed_password="$2b$12$dummy_hashed_password",  # ダミーハッシュ
                    age_range=random.choice(self.age_ranges),
                    gender=random.choice(self.genders),
                    is_active=random.random() < category["active_rate"],
                    is_email_verified=random.random() < 0.9,  # 90%が認証済み
                    created_at=created_at,
                    updated_at=created_at + timedelta(days=random.randint(0, 30)),
                    last_login_at=last_login
                )
                users.append(user)
                user_id_counter += 1

        return users

    def generate_companies(self, count: int = 100) -> List[CompanyTestData]:
        """企業テストデータ生成"""
        companies = []

        for i in range(count):
            # 企業規模に応じた設定
            scale_type = random.choices(
                ["small", "medium", "large"],
                weights=[0.6, 0.3, 0.1]
            )[0]

            if scale_type == "small":
                employee_count = random.choice(["1-9人", "10-49人"])
                capital = random.randint(1000000, 50000000)
            elif scale_type == "medium":
                employee_count = random.choice(["50-99人", "100-299人"])
                capital = random.randint(50000000, 500000000)
            else:  # large
                employee_count = random.choice(["300-999人", "1000人以上"])
                capital = random.randint(500000000, 10000000000)

            created_at = datetime.now() - timedelta(days=random.randint(30, 1095))

            company = CompanyTestData(
                company_id=i + 1,
                company_name=fake_jp.company(),
                industry_category=random.choice(self.industry_categories),
                employee_count=employee_count,
                capital=capital,
                business_outline=fake_jp.text(max_nb_chars=200),
                website_url=fake_en.url(),
                status="active",
                created_at=created_at,
                updated_at=created_at + timedelta(days=random.randint(0, 30))
            )
            companies.append(company)

        return companies

    def generate_jobs(
        self,
        count: int = 10000,
        companies: List[CompanyTestData] = None
    ) -> List[JobTestData]:
        """求人テストデータ生成"""
        if not companies:
            companies = self.generate_companies(100)

        jobs = []

        # 地域分布（設計書通り）
        region_distribution = {
            "東京都": 0.30,
            "大阪府": 0.15,
            "愛知県": 0.10,
            "その他": 0.45
        }

        # 職種分布（設計書通り）
        category_distribution = {
            "飲食・フード": 0.25,
            "販売・接客": 0.20,
            "軽作業・物流": 0.15,
            "事務・オフィス": 0.10,
            "その他": 0.30
        }

        for i in range(count):
            company = random.choice(companies)
            occupation = random.choice(self.occupations)

            # 地域選択（分布に基づく）
            prefecture_name = random.choices(
                list(region_distribution.keys()),
                weights=list(region_distribution.values())
            )[0]

            if prefecture_name == "その他":
                prefecture = random.choice(self.prefectures)
            else:
                prefecture = next(p for p in self.prefectures if p["prefecture_name"] == prefecture_name)

            # 該当都道府県の市区町村を選択
            available_cities = [c for c in self.cities if c["prefecture_id"] == prefecture["prefecture_id"]]
            city = random.choice(available_cities) if available_cities else self.cities[0]

            # 雇用形態と給与設定
            employment_type = random.choice(self.employment_types)

            if employment_type == "full_time":
                salary_min = random.randint(180000, 400000)  # 月給
                salary_max = int(salary_min * random.uniform(1.1, 1.5))
                salary_description = "月給"
            else:  # part_time等
                salary_min = random.randint(800, 2000)  # 時給
                salary_max = int(salary_min * random.uniform(1.0, 1.3))
                salary_description = "時給"

            # 作成日時（過去1年以内）
            created_at = datetime.now() - timedelta(days=random.randint(1, 365))
            expires_at = created_at + timedelta(days=random.randint(30, 90))

            job = JobTestData(
                job_id=i + 1,
                company_id=company.company_id,
                title=f"{occupation['occupation_name']} - {company.company_name}",
                description=self._generate_job_description(occupation),
                employment_type=employment_type,
                prefecture_id=prefecture["prefecture_id"],
                city_id=city["city_id"],
                station_name=f"{fake_jp.city()}駅",
                salary_min=salary_min,
                salary_max=salary_max,
                salary_description=salary_description,
                work_hours=self._generate_work_hours(employment_type),
                break_time="12:00-13:00" if employment_type == "full_time" else "シフトによる",
                vacation_days=self._generate_vacation_days(employment_type),
                benefits=self._generate_benefits(),
                qualification_required=self._generate_qualifications(),
                qualification_preferred=self._generate_preferred_qualifications(occupation),
                application_method="Web応募",
                selection_process=self._generate_selection_process(),
                contact_info=company.website_url or fake_jp.email(),
                occupation_id=occupation["occupation_id"],
                status="active",
                is_featured=random.random() < 0.1,  # 10%がおすすめ求人
                views_count=random.randint(0, 1000),
                applications_count=random.randint(0, 50),
                created_at=created_at,
                updated_at=created_at + timedelta(days=random.randint(0, 30)),
                expires_at=expires_at
            )
            jobs.append(job)

        return jobs

    def _generate_job_description(self, occupation: Dict[str, Any]) -> str:
        """求人説明文の生成"""
        templates = [
            f"{occupation['occupation_name']}として、{occupation['description']}経験者・未経験者問わず歓迎いたします。",
            f"【{occupation['category']}】{occupation['occupation_name']}のお仕事です。アットホームな職場環境で働きませんか？",
            f"{occupation['occupation_name']}の募集です。スキルアップを目指す方、大歓迎！研修制度も充実しています。"
        ]
        return random.choice(templates)

    def _generate_work_hours(self, employment_type: str) -> str:
        """勤務時間の生成"""
        if employment_type == "full_time":
            return random.choice([
                "9:00-18:00", "8:30-17:30", "10:00-19:00", "9:30-18:30"
            ])
        else:
            return random.choice([
                "シフト制", "1日4時間～", "週3日～", "土日のみ", "平日のみ"
            ])

    def _generate_vacation_days(self, employment_type: str) -> str:
        """休日の生成"""
        if employment_type == "full_time":
            return random.choice([
                "土日祝", "週休2日制", "シフト制", "土日+平日1日"
            ])
        else:
            return "シフト制"

    def _generate_benefits(self) -> str:
        """福利厚生の生成"""
        benefits_list = [
            "社会保険完備", "交通費支給", "昇給あり", "賞与あり",
            "有給休暇", "制服貸与", "研修制度", "社員割引",
            "健康診断", "退職金制度"
        ]
        selected_benefits = random.sample(benefits_list, random.randint(2, 5))
        return "、".join(selected_benefits)

    def _generate_qualifications(self) -> str:
        """応募資格の生成"""
        return random.choice([
            "不問", "高校卒業以上", "専門学校卒業以上",
            "大学卒業以上", "実務経験1年以上", "要普通自動車免許"
        ])

    def _generate_preferred_qualifications(self, occupation: Dict[str, Any]) -> str:
        """歓迎条件の生成"""
        skills = occupation.get("required_skills", [])
        if skills:
            return f"{skills[0]}の経験者優遇"
        return "経験者優遇"

    def _generate_selection_process(self) -> str:
        """選考プロセスの生成"""
        processes = [
            "書類選考→面接",
            "書類選考→筆記試験→面接",
            "面接のみ",
            "書類選考→一次面接→二次面接"
        ]
        return random.choice(processes)

    def generate_applications(
        self,
        count: int = 5000,
        users: List[UserTestData] = None,
        jobs: List[JobTestData] = None
    ) -> List[ApplicationTestData]:
        """応募履歴テストデータ生成"""
        if not users:
            users = self.generate_users(1000)
        if not jobs:
            jobs = self.generate_jobs(1000)

        applications = []
        application_statuses = [
            "applied", "screening", "interview_scheduled",
            "interviewed", "offered", "hired", "rejected", "withdrawn"
        ]

        for i in range(count):
            user = random.choice(users)
            job = random.choice(jobs)

            applied_at = fake_jp.date_time_between(
                start_date=job.created_at,
                end_date=min(datetime.now(), job.expires_at)
            )

            application = ApplicationTestData(
                application_id=i + 1,
                job_id=job.job_id,
                user_id=user.user_id,
                cover_letter=self._generate_cover_letter(),
                resume_url=f"https://example.com/resume/{user.user_id}.pdf",
                status=random.choice(application_statuses),
                applied_at=applied_at,
                created_at=applied_at,
                updated_at=applied_at + timedelta(days=random.randint(0, 14))
            )
            applications.append(application)

        return applications

    def _generate_cover_letter(self) -> str:
        """志望動機の生成"""
        templates = [
            "この度は、貴社の求人を拝見し、ぜひ応募させていただきたく連絡いたしました。",
            "求人内容を拝見し、自分のスキルを活かせると感じ、応募させていただきます。",
            "以前から貴社に興味があり、今回の募集を機に応募させていただきました。",
            "新しいことに挑戦したく、こちらの求人に応募いたします。"
        ]
        return random.choice(templates) + " よろしくお願いいたします。"

    def export_to_json(self, data: List[Any], filename: str):
        """JSONファイルにエクスポート"""
        filepath = self.output_dir / f"{filename}.json"

        # Convert dataclasses to dict and handle datetime serialization
        json_data = []
        for item in data:
            if hasattr(item, '__dict__'):
                item_dict = asdict(item) if hasattr(item, '__dataclass_fields__') else item.__dict__
            else:
                item_dict = item

            # Convert datetime objects to ISO format strings
            for key, value in item_dict.items():
                if isinstance(value, datetime):
                    item_dict[key] = value.isoformat()

            json_data.append(item_dict)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)

        print(f"Exported {len(data)} records to {filepath}")

    def export_to_csv(self, data: List[Any], filename: str):
        """CSVファイルにエクスポート"""
        if not data:
            return

        filepath = self.output_dir / f"{filename}.csv"

        # Get field names from first item
        first_item = data[0]
        if hasattr(first_item, '__dataclass_fields__'):
            fieldnames = list(asdict(first_item).keys())
        else:
            fieldnames = list(first_item.__dict__.keys())

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for item in data:
                if hasattr(item, '__dataclass_fields__'):
                    item_dict = asdict(item)
                else:
                    item_dict = item.__dict__

                # Convert datetime objects to string
                for key, value in item_dict.items():
                    if isinstance(value, datetime):
                        item_dict[key] = value.isoformat()

                writer.writerow(item_dict)

        print(f"Exported {len(data)} records to {filepath}")

    def generate_all_test_data(self):
        """全てのテストデータを生成・エクスポート"""
        print("🚀 テストデータ生成を開始します...")

        # マスターデータ
        print("📋 マスターデータを生成中...")
        self.export_to_json(self.prefectures, "prefectures")
        self.export_to_json(self.cities, "cities")
        self.export_to_json(self.occupations, "occupations")

        # トランザクションデータ
        print("👥 ユーザーデータを生成中...")
        users = self.generate_users(1000)
        self.export_to_json(users, "users")

        print("🏢 企業データを生成中...")
        companies = self.generate_companies(100)
        self.export_to_json(companies, "companies")

        print("💼 求人データを生成中...")
        jobs = self.generate_jobs(10000, companies)
        self.export_to_json(jobs, "jobs")

        print("📝 応募履歴データを生成中...")
        applications = self.generate_applications(5000, users, jobs)
        self.export_to_json(applications, "applications")

        print("✅ 全てのテストデータ生成が完了しました！")
        print(f"出力先: {self.output_dir.absolute()}")


if __name__ == "__main__":
    generator = TestDataGenerator()
    generator.generate_all_test_data()