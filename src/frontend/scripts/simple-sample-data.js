/**
 * シンプルなサンプルデータ生成スクリプト
 * TypeScriptエラーを回避してデータを生成
 */

const fs = require('fs');
const path = require('path');

// シンプルなデータ生成関数
const generateSimpleSampleData = () => {
  console.log('🚀 シンプルなサンプルデータを生成中...');

  // 都道府県リスト
  const prefectures = [
    { id: 13, name: '東京都' },
    { id: 27, name: '大阪府' },
    { id: 14, name: '神奈川県' },
    { id: 23, name: '愛知県' },
    { id: 40, name: '福岡県' },
  ];

  // 雇用形態
  const employmentTypes = [
    { id: 1, name: '正社員' },
    { id: 2, name: '契約社員' },
    { id: 3, name: '派遣社員' },
    { id: 4, name: 'アルバイト・パート' },
    { id: 5, name: 'フリーランス' },
  ];

  // 職種リスト
  const jobTitles = [
    'フロントエンドエンジニア',
    'バックエンドエンジニア',
    'フルスタックエンジニア',
    'Webデザイナー',
    'プロダクトマネージャー',
    'データサイエンティスト',
    'DevOpsエンジニア',
    'QAエンジニア',
  ];

  // 会社名リスト
  const companyNames = [
    '株式会社テックスタートアップ',
    'デジタルソリューションズ株式会社',
    '株式会社イノベーション・ラボ',
    'クリエイティブテック株式会社',
    '株式会社フューチャーシステムズ',
    'エンジニアリング・パートナーズ株式会社',
    '株式会社デベロップメント・ファクトリー',
    'ソフトウェア・ソリューションズ株式会社',
  ];

  // ランダム選択ヘルパー
  const randomChoice = (array) => array[Math.floor(Math.random() * array.length)];
  const randomRange = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min;

  // 求人データ生成（50件）
  const jobs = Array.from({ length: 50 }, (_, i) => {
    const prefecture = randomChoice(prefectures);
    const employmentType = randomChoice(employmentTypes);
    const title = randomChoice(jobTitles);
    const company = randomChoice(companyNames);
    const salaryMin = randomRange(300, 800) * 10000; // 300万〜800万
    const salaryMax = salaryMin + randomRange(100, 300) * 10000;

    return {
      id: i + 1,
      title,
      company_name: company,
      company_address: `${prefecture.name}${randomChoice(['港区', '渋谷区', '新宿区', '中央区', '千代田区'])}`,
      prefecture_id: prefecture.id,
      prefecture_name: prefecture.name,
      employment_type_id: employmentType.id,
      employment_type_name: employmentType.name,
      min_salary: salaryMin,
      max_salary: salaryMax,
      salary_type: '年収',
      description: `${title}として、最新の技術を使った開発業務を担当していただきます。チームワークを重視し、スキルアップを支援する環境が整っています。`,
      requirements: `・${title}の実務経験2年以上\\n・JavaScript、HTML、CSSの知識\\n・チームでの開発経験`,
      benefits: '各種社会保険完備、交通費全額支給、フレックスタイム制度、リモートワーク可、年次有給休暇、特別休暇',
      working_hours: '9:00〜18:00（フレックスタイム制）',
      holidays: '土日祝日、年末年始、夏季休暇、有給休暇',
      location: `${prefecture.name}（リモートワーク併用可）`,
      features: ['リモートワーク可', 'フレックスタイム', '社会保険完備', '交通費支給'],
      application_method: 'Webサイトからの応募',
      contact_info: 'hr@example.com',
      application_deadline: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      created_at: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString(),
      updated_at: new Date().toISOString(),
      published: true,
      view_count: randomRange(10, 500),
      application_count: randomRange(0, 50),
    };
  });

  // エッジケース求人（テスト用）
  const edgeCaseJobs = [
    {
      id: 998,
      title: '特殊文字★☆◆◇を含む職種',
      company_name: '株式会社テスト&カンパニー',
      description: '日本語、English、数字123、記号!@#$%を含む説明文',
      min_salary: 0,
      max_salary: 99999999,
      prefecture_id: 13,
      employment_type_id: 1,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      published: true,
    },
    {
      id: 999,
      title: 'テスト用超長いタイトル'.repeat(10),
      company_name: '超長い会社名'.repeat(5),
      description: '超長い説明文'.repeat(50),
      min_salary: 1000000,
      max_salary: 2000000,
      prefecture_id: 27,
      employment_type_id: 2,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      published: true,
    },
  ];

  // ユーザーデータ生成（20件）
  const users = Array.from({ length: 20 }, (_, i) => ({
    id: i + 1,
    email: `user${i + 1}@example.com`,
    name: `テストユーザー${i + 1}`,
    age: randomRange(22, 45),
    gender: randomChoice(['男性', '女性', 'その他']),
    prefecture_id: randomChoice(prefectures).id,
    education: randomChoice(['高校卒業', '専門学校卒業', '大学卒業', '大学院卒業']),
    work_experience: randomChoice([
      'Web制作会社でフロントエンド開発2年',
      'スタートアップでフルスタック開発3年',
      'SIerでシステム開発5年',
      '未経験からプログラミング学習中',
    ]),
    skills: randomChoice([
      'JavaScript、React、TypeScript',
      'Python、Django、PostgreSQL',
      'Java、Spring Boot、MySQL',
      'PHP、Laravel、Vue.js',
    ]),
    self_introduction: 'プログラミングに情熱を持って取り組んでおり、新しい技術の習得に積極的です。',
    desired_job_types: [randomRange(1, 5)],
    desired_annual_income: randomRange(300, 800) * 10000,
    desired_working_hours: randomChoice(['週5日', '週4日', 'フレックス希望']),
    created_at: new Date(Date.now() - Math.random() * 90 * 24 * 60 * 60 * 1000).toISOString(),
    updated_at: new Date().toISOString(),
  }));

  // マスターデータ
  const masterData = {
    prefectures,
    employmentTypes,
    industries: [
      { id: 1, name: 'IT・通信' },
      { id: 2, name: 'Webサービス' },
      { id: 3, name: 'ゲーム' },
      { id: 4, name: 'EC・通販' },
      { id: 5, name: 'SaaS' },
      { id: 6, name: 'フィンテック' },
    ],
  };

  return {
    jobs: [...jobs, ...edgeCaseJobs],
    users,
    masterData,
    metadata: {
      generatedAt: new Date().toISOString(),
      totalJobs: jobs.length + edgeCaseJobs.length,
      totalUsers: users.length,
      dataVersion: '1.0.0',
    },
  };
};

// データ統計表示
const displayDataStatistics = (data) => {
  console.log('\n📈 データ統計:');

  const jobs = data.jobs;
  const salaryStats = {
    min: Math.min(...jobs.map(j => j.min_salary || 0)),
    max: Math.max(...jobs.map(j => j.max_salary || 0)),
    avg: Math.round(jobs.reduce((sum, j) => sum + (j.min_salary || 0), 0) / jobs.length),
  };

  console.log(`💰 給与範囲: ${salaryStats.min.toLocaleString()}円 - ${salaryStats.max.toLocaleString()}円`);
  console.log(`💰 平均最低給与: ${salaryStats.avg.toLocaleString()}円`);

  // 都道府県分布
  const prefectureCount = jobs.reduce((acc, job) => {
    acc[job.prefecture_id] = (acc[job.prefecture_id] || 0) + 1;
    return acc;
  }, {});

  console.log('\n🗾 都道府県別求人数:');
  Object.entries(prefectureCount).forEach(([prefId, count]) => {
    const prefName = data.masterData.prefectures.find(p => p.id === parseInt(prefId))?.name || `ID:${prefId}`;
    console.log(`  ${prefName}: ${count}件`);
  });

  // 職種分布
  const titleCount = jobs.reduce((acc, job) => {
    const category = job.title.includes('エンジニア') ? 'エンジニア' :
                   job.title.includes('デザイナー') ? 'デザイナー' :
                   job.title.includes('マネージャー') ? 'マネージャー' : 'その他';
    acc[category] = (acc[category] || 0) + 1;
    return acc;
  }, {});

  console.log('\n👨‍💻 職種カテゴリ別求人数:');
  Object.entries(titleCount).forEach(([category, count]) => {
    console.log(`  ${category}: ${count}件`);
  });
};

// データをファイルに保存
const saveSampleData = () => {
  const sampleData = generateSimpleSampleData();
  const outputDir = path.join(__dirname, '../public/sample-data');

  // ディレクトリが存在しない場合は作成
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  // 各データを個別ファイルに保存
  fs.writeFileSync(
    path.join(outputDir, 'jobs.json'),
    JSON.stringify(sampleData.jobs, null, 2)
  );

  fs.writeFileSync(
    path.join(outputDir, 'users.json'),
    JSON.stringify(sampleData.users, null, 2)
  );

  fs.writeFileSync(
    path.join(outputDir, 'master-data.json'),
    JSON.stringify(sampleData.masterData, null, 2)
  );

  // 全体データも保存
  fs.writeFileSync(
    path.join(outputDir, 'all-sample-data.json'),
    JSON.stringify(sampleData, null, 2)
  );

  console.log('✅ サンプルデータが保存されました:');
  console.log(`📁 出力先: ${outputDir}`);
  console.log(`📊 求人データ: ${sampleData.jobs.length}件`);
  console.log(`👥 ユーザーデータ: ${sampleData.users.length}件`);

  return sampleData;
};

// メイン実行
if (require.main === module) {
  try {
    const sampleData = saveSampleData();
    displayDataStatistics(sampleData);

    console.log('\n🎉 サンプルデータの生成が完了しました！');
    console.log('💡 next.js dev サーバーでpublic/sample-dataから使用できます。');
    console.log('🚀 モックAPIサーバーを起動してテストできます。');

  } catch (error) {
    console.error('❌ エラーが発生しました:', error);
    process.exit(1);
  }
}

module.exports = { generateSimpleSampleData, saveSampleData };