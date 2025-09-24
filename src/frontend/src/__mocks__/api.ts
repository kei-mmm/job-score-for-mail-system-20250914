import { Job, SearchResults, UserProfile, ApiResponse } from '@/types';

// Mock data
const mockJobs: Job[] = [
  {
    id: 1,
    title: 'コンビニスタッフ',
    company_name: 'セブンイレブン',
    company_address: '東京都渋谷区',
    company_phone: '03-1234-5678',
    company_email: 'recruitment@seven-eleven.co.jp',
    description: 'コンビニでの接客・レジ業務を担当していただきます。お客様への笑顔の接客、レジ業務、商品陳列、清掃などを行います。',
    requirements: '未経験OK、高校生歓迎、シフト制勤務ができる方',
    benefits: '交通費支給、制服貸与、社員割引あり、昇給あり',
    hourly_wage_min: 1000,
    hourly_wage_max: 1200,
    monthly_salary_min: 150000,
    monthly_salary_max: 200000,
    min_salary: 1000,
    max_salary: 1200,
    prefecture_id: 13,
    city_id: 131,
    prefecture_name: '東京都',
    city_name: '渋谷区',
    work_location: '東京都渋谷区道玄坂1-2-3',
    employment_type: 'part-time',
    employment_type_name: 'アルバイト',
    working_hours: '9:00-22:00（シフト制）',
    application_deadline: '2024-12-31T23:59:59Z',
    features: [
      { id: 1, name: '駅近', group_name: '立地' },
      { id: 2, name: '未経験OK', group_name: '条件' }
    ],
    score: 8.5,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 2,
    title: 'カフェスタッフ',
    company_name: 'スターバックス',
    company_address: '東京都新宿区',
    description: 'カフェでの接客・ドリンク作成',
    requirements: '接客経験あり',
    benefits: '社員割引あり',
    hourly_wage_min: 1100,
    hourly_wage_max: 1300,
    prefecture_id: 13,
    city_id: 132,
    prefecture_name: '東京都',
    city_name: '新宿区',
    employment_type: 'part-time',
    employment_type_name: 'アルバイト',
    working_hours: 'シフト制',
    features: [
      { id: 3, name: '社員割引', group_name: '福利厚生' },
      { id: 4, name: '研修充実', group_name: '教育' }
    ],
    score: 7.8,
    created_at: '2024-01-02T00:00:00Z',
    updated_at: '2024-01-02T00:00:00Z',
  }
];

const mockUserProfile: UserProfile = {
  id: 1,
  email: 'test@example.com',
  first_name: '太郎',
  last_name: '田中',
  phone: '090-1234-5678',
  birth_date: '1995-01-01',
  gender: 1,
  prefecture_id: 13,
  city_id: 131,
  address: '1-2-3',
  nearest_station: 'JR渋谷駅',
  education_level: '大学卒業',
  work_experience: 'コンビニでのアルバイト経験あり',
  skills: 'コミュニケーション能力',
  self_introduction: 'よろしくお願いします',
  desired_job_types: [1, 2],
  desired_salary_min: 1000,
  desired_working_hours: '週3日程度',
  avatar_url: '',
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

export const mockApiClient = {
  // Job-related methods
  searchJobs: jest.fn().mockResolvedValue({
    success: true,
    data: {
      jobs: mockJobs,
      total: mockJobs.length,
      page: 1,
      per_page: 20,
      total_pages: 1,
    } as SearchResults
  } as ApiResponse<SearchResults>),

  getJob: jest.fn().mockImplementation((id: number) =>
    Promise.resolve({
      success: true,
      data: mockJobs.find(job => job.id === id) || mockJobs[0]
    } as ApiResponse<Job>)
  ),

  getRecommendedJobs: jest.fn().mockResolvedValue({
    success: true,
    data: mockJobs.slice(0, 3)
  } as ApiResponse<Job[]>),

  // User-related methods
  getUserProfile: jest.fn().mockResolvedValue({
    success: true,
    data: mockUserProfile
  } as ApiResponse<UserProfile>),

  updateUserProfile: jest.fn().mockImplementation((profile: UserProfile) =>
    Promise.resolve({
      success: true,
      data: { ...mockUserProfile, ...profile }
    } as ApiResponse<UserProfile>)
  ),

  // Auth methods
  login: jest.fn().mockResolvedValue({
    success: true,
    data: { token: 'mock-token', user: mockUserProfile }
  }),

  register: jest.fn().mockResolvedValue({
    success: true,
    data: { token: 'mock-token', user: mockUserProfile }
  }),

  logout: jest.fn().mockResolvedValue({
    success: true,
    data: null
  }),

  getCurrentUser: jest.fn().mockResolvedValue({
    success: true,
    data: {
      user_id: '1',
      email: 'test@example.com',
      age_range: '20-29',
      gender: 'male',
      is_active: true,
      created_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
  }),

  // Master data methods
  getPrefectures: jest.fn().mockResolvedValue({
    success: true,
    data: [
      { id: 13, pref_cd: 13, name: '東京都' },
      { id: 14, pref_cd: 14, name: '神奈川県' }
    ]
  }),

  getCities: jest.fn().mockImplementation((prefectureId?: number) => {
    const allCities = [
      { id: 131, city_cd: 131, name: '渋谷区', prefecture_id: 13, pref_cd: 13 },
      { id: 132, city_cd: 132, name: '新宿区', prefecture_id: 13, pref_cd: 13 },
      { id: 141, city_cd: 141, name: '横浜市', prefecture_id: 14, pref_cd: 14 },
      { id: 142, city_cd: 142, name: '川崎市', prefecture_id: 14, pref_cd: 14 }
    ];

    const filteredCities = prefectureId
      ? allCities.filter(city => city.pref_cd === prefectureId)
      : allCities;

    return Promise.resolve({
      success: true,
      data: filteredCities
    });
  }),

  getEmploymentTypes: jest.fn().mockResolvedValue({
    success: true,
    data: [
      { id: 1, employment_type_cd: 1, name: 'アルバイト' },
      { id: 2, employment_type_cd: 2, name: 'パート' },
      { id: 3, employment_type_cd: 3, name: '正社員' }
    ]
  }),

  getFeatures: jest.fn().mockResolvedValue({
    success: true,
    data: [
      { id: 1, name: '駅近', group_name: '立地' },
      { id: 2, name: '未経験OK', group_name: '条件' }
    ]
  }),

  getMasterData: jest.fn().mockResolvedValue({
    success: true,
    data: {
      prefectures: [
        { id: 13, name: '東京都' },
        { id: 14, name: '神奈川県' }
      ],
      cities: [
        { id: 131, name: '渋谷区', prefecture_id: 13 },
        { id: 132, name: '新宿区', prefecture_id: 13 }
      ],
      employment_types: [
        { id: 1, name: 'アルバイト' },
        { id: 2, name: 'パート' }
      ],
      salary_types: [
        { id: 1, name: '時給' },
        { id: 2, name: '日給' }
      ],
      features: [
        { id: 1, name: '駅近', group_name: '立地' },
        { id: 2, name: '未経験OK', group_name: '条件' }
      ],
      job_types: [
        { id: 1, name: 'コンビニ' },
        { id: 2, name: 'カフェ' }
      ]
    }
  }),

  // Utility methods
  trackUserAction: jest.fn().mockResolvedValue({
    success: true,
    data: null
  }),

  // Job application methods
  applyToJob: jest.fn().mockResolvedValue({
    success: true,
    data: {
      id: 1,
      job_id: 1,
      user_id: '1',
      message: 'Test application',
      status: 'pending',
      applied_at: '2024-01-01T00:00:00Z',
      updated_at: '2024-01-01T00:00:00Z',
    }
  }),

  toggleJobFavorite: jest.fn().mockResolvedValue({
    success: true,
    data: { is_favorite: true }
  }),

  // Helper methods for tests
  resetMocks: () => {
    Object.values(mockApiClient).forEach(mock => {
      if (typeof mock === 'function' && mock.mockReset) {
        mock.mockReset();
      }
    });
  },
};

export default mockApiClient;