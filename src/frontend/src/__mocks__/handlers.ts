import { rest } from 'msw'

const API_BASE_URL = 'http://localhost:8000'

export const handlers = [
  // Auth endpoints
  rest.post(`${API_BASE_URL}/api/v1/auth/register`, (req, res, ctx) => {
    return res(
      ctx.status(201),
      ctx.json({
        user_id: 1,
        email: 'test@example.com',
        access_token: 'mock_access_token',
        token_type: 'bearer',
        expires_in: 3600
      })
    )
  }),

  rest.post(`${API_BASE_URL}/api/v1/auth/login`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        access_token: 'mock_access_token',
        token_type: 'bearer',
        expires_in: 3600
      })
    )
  }),

  rest.post(`${API_BASE_URL}/api/v1/auth/refresh`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        access_token: 'new_mock_access_token',
        token_type: 'bearer',
        expires_in: 3600
      })
    )
  }),

  rest.post(`${API_BASE_URL}/api/v1/auth/logout`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        message: 'Successfully logged out'
      })
    )
  }),

  // User endpoints
  rest.get(`${API_BASE_URL}/api/v1/users/me`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        user_id: 1,
        email: 'test@example.com',
        age_range: '20-24',
        gender: '男性',
        is_active: true,
        created_at: '2024-01-01T00:00:00Z'
      })
    )
  }),

  rest.patch(`${API_BASE_URL}/api/v1/users/me`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        user_id: 1,
        email: 'test@example.com',
        age_range: '25-29',
        gender: '男性',
        is_active: true,
        updated_at: new Date().toISOString()
      })
    )
  }),

  // Job search endpoints
  rest.get(`${API_BASE_URL}/api/v1/jobs/search`, (req, res, ctx) => {
    const page = Number(req.url.searchParams.get('page')) || 1
    const perPage = Number(req.url.searchParams.get('per_page')) || 20
    const keyword = req.url.searchParams.get('keyword') || ''

    const mockJobs = [
      {
        job_id: 1,
        title: 'Webエンジニア',
        company: {
          company_name: 'テスト株式会社',
          industry_category: 'IT・通信'
        },
        employment_type: 'full_time',
        prefecture: '東京都',
        city: '渋谷区',
        salary_min: 3000000,
        salary_max: 5000000,
        salary_description: '年俸',
        features: ['リモートワーク', 'フレックスタイム'],
        is_featured: true,
        views_count: 100,
        applications_count: 10,
        created_at: '2024-01-01T00:00:00Z'
      },
      {
        job_id: 2,
        title: 'データアナリスト',
        company: {
          company_name: 'データ分析会社',
          industry_category: 'IT・通信'
        },
        employment_type: 'full_time',
        prefecture: '東京都',
        city: '新宿区',
        salary_min: 4000000,
        salary_max: 6000000,
        salary_description: '年俸',
        features: ['駅近', '研修充実'],
        is_featured: false,
        views_count: 80,
        applications_count: 5,
        created_at: '2024-01-02T00:00:00Z'
      }
    ]

    const filteredJobs = keyword
      ? mockJobs.filter(job => job.title.includes(keyword))
      : mockJobs

    return res(
      ctx.status(200),
      ctx.json({
        items: filteredJobs.slice((page - 1) * perPage, page * perPage),
        total: filteredJobs.length,
        page,
        per_page: perPage,
        pages: Math.ceil(filteredJobs.length / perPage)
      })
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/jobs/:jobId`, (req, res, ctx) => {
    const { jobId } = req.params

    if (jobId === '99999') {
      return res(
        ctx.status(404),
        ctx.json({
          detail: 'Job not found'
        })
      )
    }

    return res(
      ctx.status(200),
      ctx.json({
        job_id: Number(jobId),
        title: 'Webエンジニア',
        description: 'Webエンジニアの詳細な求人説明です。',
        company: {
          company_id: 1,
          company_name: 'テスト株式会社',
          industry_category: 'IT・通信',
          employee_count: '100-299人',
          business_outline: 'ソフトウェア開発'
        },
        employment_type: 'full_time',
        prefecture: '東京都',
        city: '渋谷区',
        station_name: 'テスト駅',
        salary_min: 3000000,
        salary_max: 5000000,
        salary_description: '年俸',
        work_hours: '9:00-18:00',
        benefits: '社会保険完備',
        features: ['リモートワーク', 'フレックスタイム'],
        is_featured: true,
        views_count: 100,
        applications_count: 10,
        created_at: '2024-01-01T00:00:00Z',
        expires_at: '2024-12-31T23:59:59Z'
      })
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/jobs/featured`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json([
        {
          job_id: 1,
          title: 'おすすめWebエンジニア',
          company: {
            company_name: 'おすすめ企業',
            industry_category: 'IT・通信'
          },
          employment_type: 'full_time',
          salary_min: 3000000,
          salary_max: 5000000,
          is_featured: true,
          features: ['リモートワーク']
        }
      ])
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/jobs/recent`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json([
        {
          job_id: 3,
          title: '新着求人',
          company: {
            company_name: '新着企業',
            industry_category: 'IT・通信'
          },
          employment_type: 'full_time',
          salary_min: 3500000,
          salary_max: 5500000,
          created_at: new Date().toISOString()
        }
      ])
    )
  }),

  // Application endpoints
  rest.post(`${API_BASE_URL}/api/v1/jobs/:jobId/apply`, (req, res, ctx) => {
    return res(
      ctx.status(201),
      ctx.json({
        application_id: 1,
        job_id: Number(req.params.jobId),
        cover_letter: 'テスト応募文',
        status: 'applied',
        applied_at: new Date().toISOString()
      })
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/applications/me`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        items: [
          {
            application_id: 1,
            job: {
              job_id: 1,
              title: 'Webエンジニア',
              company: {
                company_name: 'テスト株式会社'
              }
            },
            status: 'applied',
            applied_at: '2024-01-01T00:00:00Z'
          }
        ],
        total: 1,
        page: 1,
        per_page: 20
      })
    )
  }),

  // Recommendation endpoints
  rest.get(`${API_BASE_URL}/api/v1/recommendations/personalized`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json([
        {
          job_id: 1,
          title: 'おすすめ求人1',
          company: {
            company_name: 'おすすめ企業1'
          },
          recommendation_score: 0.95,
          recommendation_reason: 'あなたの経験にマッチしています'
        },
        {
          job_id: 2,
          title: 'おすすめ求人2',
          company: {
            company_name: 'おすすめ企業2'
          },
          recommendation_score: 0.88,
          recommendation_reason: '人気の求人です'
        }
      ])
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/recommendations/similar/:jobId`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json([
        {
          job_id: 3,
          title: '類似求人1',
          company: {
            company_name: '類似企業1'
          },
          similarity_score: 0.85
        }
      ])
    )
  }),

  // Error handlers for testing
  rest.get(`${API_BASE_URL}/api/v1/error/500`, (req, res, ctx) => {
    return res(
      ctx.status(500),
      ctx.json({
        detail: 'Internal Server Error'
      })
    )
  }),

  rest.get(`${API_BASE_URL}/api/v1/error/404`, (req, res, ctx) => {
    return res(
      ctx.status(404),
      ctx.json({
        detail: 'Not Found'
      })
    )
  }),

  // Health check
  rest.get(`${API_BASE_URL}/health`, (req, res, ctx) => {
    return res(
      ctx.status(200),
      ctx.json({
        status: 'healthy',
        timestamp: new Date().toISOString()
      })
    )
  })
]