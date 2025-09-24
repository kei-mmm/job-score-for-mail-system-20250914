/**
 * サンプルデータ作成スクリプト
 * テストファクトリーを使用してリアルなデータを生成
 */

import fs from 'fs';
import path from 'path';
import { JobFactory, UserFactory, SearchResultsFactory } from '../src/__test-utils__/test-factories';

// サンプルデータ生成関数
const generateSampleData = () => {
  console.log('🚀 リアルなサンプルデータを生成中...');

  // 1. 求人データ（50件のリアルな求人）
  const jobs = Array.from({ length: 50 }, (_, i) => ({
    ...JobFactory.realistic(),
    id: i + 1,
    created_at: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString(), // 過去30日間
    updated_at: new Date().toISOString()
  }));

  // 2. エッジケース求人データ（テスト用）
  const edgeCaseJobs = [
    ...JobFactory.edgeCase(),
    {
      ...JobFactory.realistic(),
      title: 'テスト用超長いタイトル'.repeat(10),
      id: 999,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    },
    {
      ...JobFactory.realistic(),
      title: '特殊文字★☆◆◇を含む職種',
      description: '日本語、English、数字123、記号!@#$%を含む説明文',
      id: 998,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    }
  ];

  // 3. ユーザープロフィールデータ
  const users = Array.from({ length: 20 }, (_, i) => ({
    ...UserFactory.realistic(),
    id: i + 1,
    created_at: new Date(Date.now() - Math.random() * 90 * 24 * 60 * 60 * 1000).toISOString(), // 過去90日間
  }));

  // 4. 検索結果データ（異なる検索パターン）
  const searchResults = {
    react: SearchResultsFactory.realistic(15),
    vue: SearchResultsFactory.realistic(10),
    designer: SearchResultsFactory.realistic(8),
    tokyo: SearchResultsFactory.realistic(25),
    highSalary: SearchResultsFactory.realistic(12),
    remote: SearchResultsFactory.realistic(18)
  };

  // 5. テスト用マスターデータ
  const masterData = {
    prefectures: [
      { id: 13, name: '東京都' },
      { id: 27, name: '大阪府' },
      { id: 14, name: '神奈川県' },
      { id: 23, name: '愛知県' },
      { id: 40, name: '福岡県' },
      { id: 1, name: 'その他' }
    ],
    employmentTypes: [
      { id: 1, name: '正社員' },
      { id: 2, name: '契約社員' },
      { id: 3, name: '派遣社員' },
      { id: 4, name: 'アルバイト・パート' },
      { id: 5, name: 'フリーランス' }
    ],
    industries: [
      { id: 1, name: 'IT・通信' },
      { id: 2, name: 'Webサービス' },
      { id: 3, name: 'ゲーム' },
      { id: 4, name: 'EC・通販' },
      { id: 5, name: 'SaaS' },
      { id: 6, name: 'フィンテック' }
    ]
  };

  return {
    jobs: [...jobs, ...edgeCaseJobs],
    users,
    searchResults,
    masterData,
    metadata: {
      generatedAt: new Date().toISOString(),
      totalJobs: jobs.length + edgeCaseJobs.length,
      totalUsers: users.length,
      dataVersion: '1.0.0'
    }
  };
};

// データをJSONファイルに保存
const saveSampleData = () => {
  const sampleData = generateSampleData();
  const outputDir = path.join(__dirname, '../public/sample-data');

  // ディレクトリが存在しない場合は作成
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  // 各データを個別のファイルに保存
  fs.writeFileSync(
    path.join(outputDir, 'jobs.json'),
    JSON.stringify(sampleData.jobs, null, 2)
  );

  fs.writeFileSync(
    path.join(outputDir, 'users.json'),
    JSON.stringify(sampleData.users, null, 2)
  );

  fs.writeFileSync(
    path.join(outputDir, 'search-results.json'),
    JSON.stringify(sampleData.searchResults, null, 2)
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
  console.log(`🔍 検索結果パターン: ${Object.keys(sampleData.searchResults).length}種類`);

  return sampleData;
};

// データ統計の表示
const displayDataStatistics = (data: any) => {
  console.log('\n📈 データ統計:');

  // 求人データ統計
  const jobs = data.jobs;
  const salaryStats = {
    min: Math.min(...jobs.map((j: any) => j.min_salary || j.salary_min || 0)),
    max: Math.max(...jobs.map((j: any) => j.max_salary || j.salary_max || 0)),
    avg: Math.round(jobs.reduce((sum: number, j: any) => sum + (j.min_salary || j.salary_min || 0), 0) / jobs.length)
  };

  console.log(`💰 給与範囲: ${salaryStats.min.toLocaleString()}円 - ${salaryStats.max.toLocaleString()}円`);
  console.log(`💰 平均最低給与: ${salaryStats.avg.toLocaleString()}円`);

  // 都道府県分布
  const prefectureCount = jobs.reduce((acc: any, job: any) => {
    acc[job.prefecture_id] = (acc[job.prefecture_id] || 0) + 1;
    return acc;
  }, {});

  console.log('\n🗾 都道府県別求人数:');
  Object.entries(prefectureCount).forEach(([prefId, count]) => {
    const prefName = data.masterData.prefectures.find((p: any) => p.id === parseInt(prefId))?.name || `ID:${prefId}`;
    console.log(`  ${prefName}: ${count}件`);
  });

  // 職種分布
  const titleCount = jobs.reduce((acc: any, job: any) => {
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

// メイン実行
if (require.main === module) {
  try {
    const sampleData = saveSampleData();
    displayDataStatistics(sampleData);

    console.log('\n🎉 サンプルデータの生成が完了しました！');
    console.log('💡 アプリケーションで実際のデータとして使用できます。');

  } catch (error) {
    console.error('❌ エラーが発生しました:', error);
    process.exit(1);
  }
}

export { generateSampleData, saveSampleData };