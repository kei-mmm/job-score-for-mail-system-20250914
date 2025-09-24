/**
 * 高品質テストデータファクトリー
 * リアルなデータパターンとエッジケースを提供
 */

import { Job, UserProfile, SearchResults, Prefecture, City, EmploymentType, Feature } from '@/types';

// 実際のデータ分布を反映した重み付き選択ヘルパー
const weightedChoice = <T>(options: Array<{ weight: number; value: T }>): T => {
  const totalWeight = options.reduce((sum, option) => sum + option.weight, 0);
  let random = Math.random() * totalWeight;

  for (const option of options) {
    if (random < option.weight) {
      return option.value;
    }
    random -= option.weight;
  }

  return options[options.length - 1].value;
};

// 日本の実際の地域分布を反映
const PREFECTURE_DISTRIBUTION = [
  { weight: 0.30, value: { id: 13, name: '東京都' } },
  { weight: 0.15, value: { id: 27, name: '大阪府' } },
  { weight: 0.10, value: { id: 14, name: '神奈川県' } },
  { weight: 0.08, value: { id: 23, name: '愛知県' } },
  { weight: 0.05, value: { id: 40, name: '福岡県' } },
  { weight: 0.32, value: { id: 1, name: 'その他' } },
];

// IT業界の実際の職種分布
const JOB_TITLE_DISTRIBUTION = [
  { weight: 0.25, value: 'フロントエンドエンジニア' },
  { weight: 0.20, value: 'バックエンドエンジニア' },
  { weight: 0.15, value: 'フルスタックエンジニア' },
  { weight: 0.10, value: 'Webデザイナー' },
  { weight: 0.10, value: 'プロダクトマネージャー' },
  { weight: 0.08, value: 'データサイエンティスト' },
  { weight: 0.07, value: 'DevOpsエンジニア' },
  { weight: 0.05, value: 'QAエンジニア' },
];

// 実際の給与分布（年収）
const SALARY_DISTRIBUTION = [
  { weight: 0.15, value: { min: 3000000, max: 4000000 } },
  { weight: 0.25, value: { min: 4000000, max: 5000000 } },
  { weight: 0.20, value: { min: 5000000, max: 6000000 } },
  { weight: 0.15, value: { min: 6000000, max: 7000000 } },
  { weight: 0.10, value: { min: 7000000, max: 8000000 } },
  { weight: 0.10, value: { min: 8000000, max: 10000000 } },
  { weight: 0.05, value: { min: 10000000, max: 15000000 } },
];

/**
 * 求人データファクトリー
 */
export class JobFactory {
  /**
   * リアルなパターンの求人データを生成
   */
  static realistic(overrides: Partial<Job> = {}): Job {
    const prefecture = weightedChoice(PREFECTURE_DISTRIBUTION);
    const title = weightedChoice(JOB_TITLE_DISTRIBUTION);
    const salary = weightedChoice(SALARY_DISTRIBUTION);

    return {
      id: Math.floor(Math.random() * 99999) + 1,
      title,
      company_name: this.generateCompanyName(),
      company_address: `${prefecture.name}${this.generateAddress()}`,
      company_phone: this.generatePhoneNumber(),
      company_email: this.generateCompanyEmail(),
      description: this.generateJobDescription(title),
      requirements: this.generateRequirements(title),
      benefits: this.generateBenefits(),
      hourly_wage_min: Math.floor(salary.min / 2000), // 年収から時給概算
      hourly_wage_max: Math.floor(salary.max / 2000),
      monthly_salary_min: Math.floor(salary.min / 12),
      monthly_salary_max: Math.floor(salary.max / 12),
      min_salary: salary.min,
      max_salary: salary.max,
      prefecture_id: prefecture.id,
      city_id: prefecture.id * 10 + Math.floor(Math.random() * 9) + 1,
      prefecture_name: prefecture.name,
      city_name: this.generateCityName(prefecture.name),
      work_location: `${prefecture.name}${this.generateDetailedAddress()}`,
      employment_type: this.generateEmploymentType(),
      employment_type_name: this.getEmploymentTypeName(this.generateEmploymentType()),
      working_hours: this.generateWorkingHours(),
      application_deadline: this.generateDeadline(),
      features: this.generateFeatures(),
      score: Math.random() * 10,
      created_at: this.generateCreatedAt(),
      updated_at: this.generateUpdatedAt(),
      ...overrides,
    };
  }

  /**
   * エッジケース用の求人データ
   */
  static edgeCase(caseType: 'long_text' | 'minimal' | 'high_salary' | 'special_chars'): Job {
    const base = this.realistic();

    switch (caseType) {
      case 'long_text':
        return {
          ...base,
          title: 'a'.repeat(200) + 'の長いタイトルテスト',
          description: 'とても長い説明文'.repeat(100),
          requirements: '長い必要スキル'.repeat(50),
        };

      case 'minimal':
        return {
          ...base,
          title: 'A',
          description: '最小限',
          requirements: '無',
          benefits: undefined,
          features: [],
        };

      case 'high_salary':
        return {
          ...base,
          min_salary: 50000000,
          max_salary: 100000000,
          monthly_salary_min: 4166666,
          monthly_salary_max: 8333333,
        };

      case 'special_chars':
        return {
          ...base,
          title: '特殊文字☆★◆◇●○▲▼テスト',
          company_name: '株式会社テスト&Co.（テスト）',
          description: 'HTML<script>alert("test")</script>タグテスト',
        };

      default:
        return base;
    }
  }

  /**
   * 大量データ生成（パフォーマンステスト用）
   */
  static bulk(count: number): Job[] {
    return Array.from({ length: count }, (_, index) => ({
      ...this.realistic(),
      id: index + 1,
    }));
  }

  // プライベートヘルパーメソッド
  private static generateCompanyName(): string {
    const types = ['株式会社', '有限会社', '合同会社', ''];
    const names = ['テクノロジー', 'システム', 'ソリューション', 'イノベーション', 'クリエイティブ'];
    const suffixes = ['', 'ジャパン', 'ラボ', 'スタジオ', 'ワークス'];

    const type = types[Math.floor(Math.random() * types.length)];
    const name = names[Math.floor(Math.random() * names.length)];
    const suffix = suffixes[Math.floor(Math.random() * suffixes.length)];

    return `${type}${name}${suffix}`.trim();
  }

  private static generatePhoneNumber(): string {
    const area = ['03', '06', '052', '092'][Math.floor(Math.random() * 4)];
    const number = Math.floor(Math.random() * 90000000) + 10000000;
    return `${area}-${number.toString().slice(0, 4)}-${number.toString().slice(4)}`;
  }

  private static generateCompanyEmail(): string {
    const domains = ['example.com', 'test.co.jp', 'sample.net', 'demo.org'];
    const domain = domains[Math.floor(Math.random() * domains.length)];
    return `recruit@${domain}`;
  }

  private static generateJobDescription(title: string): string {
    const templates = {
      'フロントエンドエンジニア': 'React、TypeScript、Next.jsを使用したWebアプリケーション開発をお任せします。',
      'バックエンドエンジニア': 'Node.js、Python、Go言語を使用したAPI開発とインフラ構築を担当していただきます。',
      'Webデザイナー': 'Figma、Adobe Creative Suiteを使用したUI/UXデザインとフロントエンド実装を行います。',
    };

    return templates[title as keyof typeof templates] || '新しい技術を活用したサービス開発に携わっていただきます。';
  }

  private static generateRequirements(title: string): string {
    const skillSets = {
      'フロントエンドエンジニア': 'React、TypeScript経験2年以上、HTML/CSS、Git使用経験',
      'バックエンドエンジニア': 'Node.jsまたはPython経験、データベース設計経験、AWS/GCP使用経験',
      'Webデザイナー': 'Figma、Photoshop、Illustrator使用経験、HTML/CSS知識',
    };

    return skillSets[title as keyof typeof skillSets] || '関連分野での実務経験';
  }

  private static generateBenefits(): string {
    const benefits = ['交通費支給', '社会保険完備', 'リモートワーク可', '副業OK', '書籍購入支援'];
    const selected = benefits.sort(() => 0.5 - Math.random()).slice(0, Math.floor(Math.random() * 3) + 2);
    return selected.join('、');
  }

  private static generateFeatures(): Feature[] {
    const allFeatures = [
      { id: 1, name: '駅近', group_name: '立地' },
      { id: 2, name: '未経験OK', group_name: '条件' },
      { id: 3, name: 'リモートワーク', group_name: '働き方' },
      { id: 4, name: 'フレックス', group_name: '働き方' },
      { id: 5, name: '副業OK', group_name: '条件' },
    ];

    const count = Math.floor(Math.random() * 3) + 1;
    return allFeatures.sort(() => 0.5 - Math.random()).slice(0, count);
  }

  private static generateEmploymentType(): string {
    const types = ['full-time', 'part-time', 'contract', 'freelance'];
    return types[Math.floor(Math.random() * types.length)];
  }

  private static getEmploymentTypeName(type: string): string {
    const names = {
      'full-time': '正社員',
      'part-time': 'アルバイト',
      'contract': '契約社員',
      'freelance': 'フリーランス',
    };
    return names[type as keyof typeof names] || '正社員';
  }

  private static generateWorkingHours(): string {
    const patterns = [
      '9:00-18:00',
      '10:00-19:00',
      'フレックスタイム',
      '9:00-17:30',
      'シフト制',
    ];
    return patterns[Math.floor(Math.random() * patterns.length)];
  }

  private static generateDeadline(): string {
    const futureDate = new Date();
    futureDate.setDate(futureDate.getDate() + Math.floor(Math.random() * 60) + 7);
    return futureDate.toISOString();
  }

  private static generateCreatedAt(): string {
    const pastDate = new Date();
    pastDate.setDate(pastDate.getDate() - Math.floor(Math.random() * 30));
    return pastDate.toISOString();
  }

  private static generateUpdatedAt(): string {
    const pastDate = new Date();
    pastDate.setDate(pastDate.getDate() - Math.floor(Math.random() * 7));
    return pastDate.toISOString();
  }

  private static generateAddress(): string {
    return `区${Math.floor(Math.random() * 9) + 1}-${Math.floor(Math.random() * 20) + 1}-${Math.floor(Math.random() * 20) + 1}`;
  }

  private static generateCityName(prefecture: string): string {
    if (prefecture === '東京都') {
      const tokyoWards = ['渋谷区', '新宿区', '港区', '千代田区', '中央区'];
      return tokyoWards[Math.floor(Math.random() * tokyoWards.length)];
    }
    return `${prefecture.slice(0, -1)}市`;
  }

  private static generateDetailedAddress(): string {
    return `区${Math.floor(Math.random() * 9) + 1}-${Math.floor(Math.random() * 20) + 1}-${Math.floor(Math.random() * 20) + 1} テストビル${Math.floor(Math.random() * 20) + 1}F`;
  }
}

/**
 * ユーザープロファイルファクトリー
 */
export class UserFactory {
  static realistic(overrides: Partial<UserProfile> = {}): UserProfile {
    const prefecture = weightedChoice(PREFECTURE_DISTRIBUTION);

    return {
      id: Math.floor(Math.random() * 9999) + 1,
      email: this.generateEmail(),
      first_name: this.generateFirstName(),
      last_name: this.generateLastName(),
      phone: this.generatePhoneNumber(),
      birth_date: this.generateBirthDate(),
      gender: Math.floor(Math.random() * 3) + 1,
      prefecture_id: prefecture.id,
      city_id: prefecture.id * 10 + Math.floor(Math.random() * 9) + 1,
      address: JobFactory['generateAddress'](),
      nearest_station: this.generateStation(),
      education_level: this.generateEducationLevel(),
      work_experience: this.generateWorkExperience(),
      skills: this.generateSkills(),
      self_introduction: this.generateSelfIntroduction(),
      desired_job_types: this.generateDesiredJobTypes(),
      desired_salary_min: Math.floor(Math.random() * 3000000) + 3000000,
      desired_working_hours: this.generateDesiredWorkingHours(),
      avatar_url: '',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      ...overrides,
    };
  }

  private static generateEmail(): string {
    const names = ['tanaka', 'suzuki', 'takahashi', 'watanabe', 'ito'];
    const name = names[Math.floor(Math.random() * names.length)];
    const domain = ['gmail.com', 'yahoo.co.jp', 'outlook.com'][Math.floor(Math.random() * 3)];
    return `${name}.test@${domain}`;
  }

  private static generateFirstName(): string {
    const names = ['太郎', '花子', '次郎', '美香', '健太', '由美'];
    return names[Math.floor(Math.random() * names.length)];
  }

  private static generateLastName(): string {
    const names = ['田中', '鈴木', '高橋', '渡辺', '伊藤', '佐藤'];
    return names[Math.floor(Math.random() * names.length)];
  }

  private static generatePhoneNumber(): string {
    return `090-${Math.floor(Math.random() * 9000) + 1000}-${Math.floor(Math.random() * 9000) + 1000}`;
  }

  private static generateBirthDate(): string {
    const year = Math.floor(Math.random() * 30) + 1980;
    const month = Math.floor(Math.random() * 12) + 1;
    const day = Math.floor(Math.random() * 28) + 1;
    return `${year}-${month.toString().padStart(2, '0')}-${day.toString().padStart(2, '0')}`;
  }

  private static generateStation(): string {
    const stations = ['JR新宿駅', 'JR渋谷駅', '地下鉄銀座駅', 'JR品川駅', '私鉄池袋駅'];
    return stations[Math.floor(Math.random() * stations.length)];
  }

  private static generateEducationLevel(): string {
    const levels = ['高校卒業', '専門学校卒業', '大学卒業', '大学院卒業'];
    return levels[Math.floor(Math.random() * levels.length)];
  }

  private static generateWorkExperience(): string {
    const experiences = [
      'Web制作会社でフロントエンド開発2年',
      'スタートアップでフルスタック開発3年',
      'SIerでシステム開発5年',
      '未経験からプログラミング学習中'
    ];
    return experiences[Math.floor(Math.random() * experiences.length)];
  }

  private static generateSkills(): string {
    const skills = ['JavaScript', 'React', 'TypeScript', 'Python', 'HTML/CSS', 'Git'];
    const selected = skills.sort(() => 0.5 - Math.random()).slice(0, Math.floor(Math.random() * 4) + 2);
    return selected.join('、');
  }

  private static generateSelfIntroduction(): string {
    return 'プログラミングに情熱を持って取り組んでおり、新しい技術の習得に積極的です。チームワークを大切にし、ユーザー目線でのサービス開発を心がけています。';
  }

  private static generateDesiredJobTypes(): number[] {
    const types = [1, 2, 3, 4, 5];
    const count = Math.floor(Math.random() * 3) + 1;
    return types.sort(() => 0.5 - Math.random()).slice(0, count);
  }

  private static generateDesiredWorkingHours(): string {
    const patterns = ['週5日', '週4日', '週3日', 'フレックス希望', 'フルタイム'];
    return patterns[Math.floor(Math.random() * patterns.length)];
  }
}

/**
 * 検索結果ファクトリー
 */
export class SearchResultsFactory {
  static realistic(jobCount: number = 20): SearchResults {
    return {
      jobs: JobFactory.bulk(jobCount),
      total: jobCount + Math.floor(Math.random() * 1000),
      page: 1,
      per_page: 20,
      total_pages: Math.ceil((jobCount + Math.floor(Math.random() * 1000)) / 20),
    };
  }

  static empty(): SearchResults {
    return {
      jobs: [],
      total: 0,
      page: 1,
      per_page: 20,
      total_pages: 0,
    };
  }

  static withPagination(page: number, totalJobs: number): SearchResults {
    const perPage = 20;
    const totalPages = Math.ceil(totalJobs / perPage);
    const startIndex = (page - 1) * perPage;
    const endIndex = Math.min(startIndex + perPage, totalJobs);
    const jobsForPage = endIndex - startIndex;

    return {
      jobs: JobFactory.bulk(jobsForPage),
      total: totalJobs,
      page,
      per_page: perPage,
      total_pages: totalPages,
    };
  }
}

/**
 * マスターデータファクトリー
 */
export class MasterDataFactory {
  static prefectures(): Prefecture[] {
    return [
      { id: 13, pref_cd: 13, name: '東京都' },
      { id: 14, pref_cd: 14, name: '神奈川県' },
      { id: 27, pref_cd: 27, name: '大阪府' },
      { id: 23, pref_cd: 23, name: '愛知県' },
      { id: 40, pref_cd: 40, name: '福岡県' },
    ];
  }

  static cities(prefectureId?: number): City[] {
    const allCities = [
      { id: 131, city_cd: 131, name: '渋谷区', prefecture_id: 13, pref_cd: 13 },
      { id: 132, city_cd: 132, name: '新宿区', prefecture_id: 13, pref_cd: 13 },
      { id: 133, city_cd: 133, name: '港区', prefecture_id: 13, pref_cd: 13 },
      { id: 141, city_cd: 141, name: '横浜市', prefecture_id: 14, pref_cd: 14 },
      { id: 142, city_cd: 142, name: '川崎市', prefecture_id: 14, pref_cd: 14 },
      { id: 271, city_cd: 271, name: '大阪市', prefecture_id: 27, pref_cd: 27 },
    ];

    return prefectureId
      ? allCities.filter(city => city.pref_cd === prefectureId)
      : allCities;
  }

  static employmentTypes(): EmploymentType[] {
    return [
      { id: 1, employment_type_cd: 1, name: '正社員' },
      { id: 2, employment_type_cd: 2, name: 'アルバイト' },
      { id: 3, employment_type_cd: 3, name: '契約社員' },
      { id: 4, employment_type_cd: 4, name: 'フリーランス' },
    ];
  }

  static features(): Feature[] {
    return [
      { id: 1, name: '駅近', group_name: '立地' },
      { id: 2, name: '未経験OK', group_name: '条件' },
      { id: 3, name: 'リモートワーク', group_name: '働き方' },
      { id: 4, name: 'フレックス', group_name: '働き方' },
      { id: 5, name: '副業OK', group_name: '条件' },
      { id: 6, name: '社員割引', group_name: '福利厚生' },
    ];
  }
}