/**
 * モックAPIサーバー
 * リアルなサンプルデータを使用してAPIエンドポイントをシミュレート
 */

import express from 'express';
import cors from 'cors';
import fs from 'fs';
import path from 'path';
import { generateSampleData } from './create-sample-data';

const app = express();
const PORT = 3001;

// ミドルウェア設定
app.use(cors());
app.use(express.json());

// サンプルデータを読み込み
let sampleData: any;

try {
  const dataPath = path.join(__dirname, '../public/sample-data/all-sample-data.json');
  if (fs.existsSync(dataPath)) {
    sampleData = JSON.parse(fs.readFileSync(dataPath, 'utf8'));
    console.log('✅ 既存のサンプルデータを読み込みました');
  } else {
    console.log('📝 新しいサンプルデータを生成中...');
    sampleData = generateSampleData();
  }
} catch (error) {
  console.log('🔄 サンプルデータを新規生成します...');
  sampleData = generateSampleData();
}

// API エンドポイント

// 1. 求人検索API
app.get('/api/jobs', (req, res) => {
  const {
    keyword,
    prefecture_id,
    employment_type_id,
    salary_min,
    salary_max,
    page = '1',
    per_page = '20'
  } = req.query;

  let filteredJobs = [...sampleData.jobs];

  // キーワード検索
  if (keyword) {
    const searchTerm = (keyword as string).toLowerCase();
    filteredJobs = filteredJobs.filter(job =>
      job.title.toLowerCase().includes(searchTerm) ||
      job.description.toLowerCase().includes(searchTerm) ||
      job.company_name.toLowerCase().includes(searchTerm)
    );
  }

  // 都道府県フィルター
  if (prefecture_id) {
    filteredJobs = filteredJobs.filter(job =>
      job.prefecture_id === parseInt(prefecture_id as string)
    );
  }

  // 雇用形態フィルター
  if (employment_type_id) {
    filteredJobs = filteredJobs.filter(job =>
      job.employment_type_id === parseInt(employment_type_id as string)
    );
  }

  // 給与フィルター
  if (salary_min) {
    filteredJobs = filteredJobs.filter(job =>
      job.salary_max >= parseInt(salary_min as string)
    );
  }

  if (salary_max) {
    filteredJobs = filteredJobs.filter(job =>
      job.salary_min <= parseInt(salary_max as string)
    );
  }

  // ページネーション
  const pageNum = parseInt(page as string);
  const perPageNum = parseInt(per_page as string);
  const total = filteredJobs.length;
  const totalPages = Math.ceil(total / perPageNum);
  const startIndex = (pageNum - 1) * perPageNum;
  const endIndex = startIndex + perPageNum;
  const paginatedJobs = filteredJobs.slice(startIndex, endIndex);

  // レスポンス遅延をシミュレート（実際のAPI体験）
  const delay = Math.random() * 500 + 100; // 100-600ms

  setTimeout(() => {
    res.json({
      success: true,
      data: {
        jobs: paginatedJobs,
        pagination: {
          page: pageNum,
          per_page: perPageNum,
          total,
          total_pages: totalPages,
          has_next: pageNum < totalPages,
          has_prev: pageNum > 1
        },
        filters_applied: {
          keyword: keyword || null,
          prefecture_id: prefecture_id ? parseInt(prefecture_id as string) : null,
          employment_type_id: employment_type_id ? parseInt(employment_type_id as string) : null,
          salary_range: {
            min: salary_min ? parseInt(salary_min as string) : null,
            max: salary_max ? parseInt(salary_max as string) : null
          }
        }
      }
    });
  }, delay);
});

// 2. 求人詳細API
app.get('/api/jobs/:id', (req, res) => {
  const jobId = parseInt(req.params.id);
  const job = sampleData.jobs.find((j: any) => j.id === jobId);

  if (!job) {
    return res.status(404).json({
      success: false,
      error: {
        type: 'NOT_FOUND',
        message: '指定された求人が見つかりません',
        status: 404
      }
    });
  }

  // 関連求人も取得（同じ会社または同じ職種）
  const relatedJobs = sampleData.jobs
    .filter((j: any) =>
      j.id !== jobId &&
      (j.company_name === job.company_name || j.title.includes(job.title.split(' ')[0]))
    )
    .slice(0, 5);

  setTimeout(() => {
    res.json({
      success: true,
      data: {
        job,
        related_jobs: relatedJobs
      }
    });
  }, Math.random() * 300 + 50);
});

// 3. ユーザー認証API
app.post('/api/auth/login', (req, res) => {
  const { email, password } = req.body;

  // テスト用の認証チェック
  const testUsers = [
    { email: 'test@example.com', password: 'password123' },
    { email: 'demo@test.com', password: 'demo123' },
    { email: 'user@sample.com', password: 'user123' }
  ];

  const user = testUsers.find(u => u.email === email && u.password === password);

  setTimeout(() => {
    if (user) {
      const userProfile = sampleData.users[0]; // サンプルユーザー
      res.json({
        success: true,
        data: {
          token: 'mock_jwt_token_' + Date.now(),
          user: {
            ...userProfile,
            email: user.email
          }
        }
      });
    } else {
      res.status(401).json({
        success: false,
        error: {
          type: 'AUTHENTICATION_ERROR',
          message: 'メールアドレスまたはパスワードが正しくありません',
          status: 401
        }
      });
    }
  }, Math.random() * 1000 + 500); // 認証は少し時間がかかる
});

// 4. ユーザー登録API
app.post('/api/auth/register', (req, res) => {
  const { email, password, name } = req.body;

  // バリデーション
  if (!email || !password || !name) {
    return res.status(400).json({
      success: false,
      error: {
        type: 'VALIDATION_ERROR',
        message: '必須項目が入力されていません',
        status: 400
      }
    });
  }

  setTimeout(() => {
    const newUser = {
      id: Date.now(),
      email,
      name,
      created_at: new Date().toISOString(),
      ...sampleData.users[0] // サンプルプロフィールをベースに
    };

    res.json({
      success: true,
      data: {
        token: 'mock_jwt_token_' + Date.now(),
        user: newUser
      }
    });
  }, Math.random() * 800 + 400);
});

// 5. マスターデータAPI
app.get('/api/master/:type', (req, res) => {
  const { type } = req.params;
  const masterData = sampleData.masterData;

  if (!masterData[type]) {
    return res.status(404).json({
      success: false,
      error: {
        type: 'NOT_FOUND',
        message: '指定されたマスターデータが見つかりません',
        status: 404
      }
    });
  }

  res.json({
    success: true,
    data: masterData[type]
  });
});

// 6. 人気求人ランキングAPI
app.get('/api/jobs/popular', (req, res) => {
  const popularJobs = sampleData.jobs
    .sort(() => Math.random() - 0.5) // ランダムソート
    .slice(0, 10)
    .map((job: any, index: number) => ({
      ...job,
      rank: index + 1,
      view_count: Math.floor(Math.random() * 1000) + 100,
      application_count: Math.floor(Math.random() * 50) + 1
    }));

  setTimeout(() => {
    res.json({
      success: true,
      data: {
        ranking: popularJobs,
        updated_at: new Date().toISOString()
      }
    });
  }, Math.random() * 400 + 100);
});

// 7. 求人統計API
app.get('/api/jobs/stats', (req, res) => {
  const jobs = sampleData.jobs;

  const stats = {
    total_jobs: jobs.length,
    by_prefecture: {},
    by_employment_type: {},
    salary_distribution: {
      ranges: [
        { range: '300万円未満', count: 0 },
        { range: '300-400万円', count: 0 },
        { range: '400-500万円', count: 0 },
        { range: '500-600万円', count: 0 },
        { range: '600-700万円', count: 0 },
        { range: '700万円以上', count: 0 }
      ]
    },
    popular_technologies: [
      { name: 'React', count: Math.floor(Math.random() * 30) + 10 },
      { name: 'Vue.js', count: Math.floor(Math.random() * 25) + 8 },
      { name: 'TypeScript', count: Math.floor(Math.random() * 35) + 15 },
      { name: 'Node.js', count: Math.floor(Math.random() * 20) + 5 },
      { name: 'Python', count: Math.floor(Math.random() * 18) + 7 }
    ]
  };

  // 統計データ計算
  jobs.forEach((job: any) => {
    // 都道府県別統計
    const prefId = job.prefecture_id;
    stats.by_prefecture[prefId] = (stats.by_prefecture[prefId] || 0) + 1;

    // 雇用形態別統計
    const empType = job.employment_type_id;
    stats.by_employment_type[empType] = (stats.by_employment_type[empType] || 0) + 1;

    // 給与分布
    const salaryMin = job.salary_min;
    if (salaryMin < 3000000) stats.salary_distribution.ranges[0].count++;
    else if (salaryMin < 4000000) stats.salary_distribution.ranges[1].count++;
    else if (salaryMin < 5000000) stats.salary_distribution.ranges[2].count++;
    else if (salaryMin < 6000000) stats.salary_distribution.ranges[3].count++;
    else if (salaryMin < 7000000) stats.salary_distribution.ranges[4].count++;
    else stats.salary_distribution.ranges[5].count++;
  });

  setTimeout(() => {
    res.json({
      success: true,
      data: stats
    });
  }, Math.random() * 600 + 200);
});

// エラーハンドリング
app.use((err: any, req: any, res: any, next: any) => {
  console.error('❌ サーバーエラー:', err);
  res.status(500).json({
    success: false,
    error: {
      type: 'INTERNAL_SERVER_ERROR',
      message: 'サーバー内部エラーが発生しました',
      status: 500
    }
  });
});

// サーバー起動
app.listen(PORT, () => {
  console.log(`🚀 モックAPIサーバーが起動しました`);
  console.log(`📡 URL: http://localhost:${PORT}`);
  console.log(`📊 サンプルデータ:`);
  console.log(`   - 求人: ${sampleData.jobs.length}件`);
  console.log(`   - ユーザー: ${sampleData.users.length}件`);
  console.log(`   - 検索パターン: ${Object.keys(sampleData.searchResults).length}種類`);
  console.log('');
  console.log('🛠️  利用可能なエンドポイント:');
  console.log('   GET  /api/jobs - 求人検索');
  console.log('   GET  /api/jobs/:id - 求人詳細');
  console.log('   GET  /api/jobs/popular - 人気求人ランキング');
  console.log('   GET  /api/jobs/stats - 求人統計');
  console.log('   POST /api/auth/login - ログイン');
  console.log('   POST /api/auth/register - ユーザー登録');
  console.log('   GET  /api/master/:type - マスターデータ');
  console.log('');
  console.log('🧪 テスト用ログイン情報:');
  console.log('   Email: test@example.com, Password: password123');
  console.log('   Email: demo@test.com, Password: demo123');
});

export default app;