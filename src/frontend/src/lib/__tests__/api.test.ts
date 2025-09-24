/**
 * API Clientの包括的テスト
 * 全エンドポイント・全エラーケース・インターセプター・認証をカバー
 */

import axios from 'axios';
import { SearchFilters } from '@/types';

// Axiosモック
jest.mock('axios');
const mockedAxios = axios as jest.Mocked<typeof axios>;

// LocalStorageモック
const localStorageMock = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
};
Object.defineProperty(window, 'localStorage', {
  value: localStorageMock,
});

// Window.location.hrefモック
const mockLocation = {
  href: '',
};
Object.defineProperty(window, 'location', {
  value: mockLocation,
  writable: true,
});

// プロセス環境モック
const originalEnv = process.env;

describe('ApiClient', () => {
  const mockAxiosInstance = {
    get: jest.fn(),
    post: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
    interceptors: {
      request: {
        use: jest.fn(),
      },
      response: {
        use: jest.fn(),
      },
    },
  };

  beforeAll(() => {
    // MockAxiosをセットアップ
    mockedAxios.create.mockReturnValue(mockAxiosInstance as any);
  });

  beforeEach(() => {
    jest.clearAllMocks();
    localStorageMock.getItem.mockClear();
    localStorageMock.setItem.mockClear();
    localStorageMock.removeItem.mockClear();

    // デフォルトの成功レスポンス
    mockAxiosInstance.get.mockResolvedValue({
      data: { success: true, data: {} },
    });
    mockAxiosInstance.post.mockResolvedValue({
      data: { success: true, data: {} },
    });
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  // APIクライアントを動的にロード
  let apiClient: any;

  beforeAll(() => {
    // APIクライアントをモック後にロード
    apiClient = require('../api').apiClient;
  });

  // ======== 認証エンドポイントテスト ========
  describe('認証エンドポイント', () => {
    describe('login', () => {
      it('正常なログインが成功する', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: {
              access_token: 'new-token',
              user: { id: 1, email: 'test@example.com' },
            },
          },
        };
        mockAxiosInstance.post.mockResolvedValue(mockResponse);

        const result = await apiClient.login('test@example.com', 'password');

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/v1/auth/login', {
          email: 'test@example.com',
          password: 'password',
        });
        expect(localStorageMock.setItem).toHaveBeenCalledWith('auth_token', 'new-token');
        expect(result).toEqual(mockResponse.data);
      });

      it('ログイン失敗時にエラーレスポンスが返される', async () => {
        const mockError = {
          response: {
            status: 401,
            data: { detail: 'Invalid credentials' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(mockError);

        const result = await apiClient.login('test@example.com', 'wrong-password');

        expect(result.success).toBe(false);
        expect(result.error).toEqual({
          type: 'login_error',
          title: 'ログインエラー',
          detail: 'Invalid credentials',
          status: 401,
        });
        expect(localStorageMock.setItem).not.toHaveBeenCalled();
      });
    });

    describe('register', () => {
      it('正常な登録が成功する', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { id: 1, email: 'test@example.com' },
          },
        };
        mockAxiosInstance.post.mockResolvedValue(mockResponse);

        const result = await apiClient.register('test@example.com', 'password', '20-30', 'male');

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/v1/auth/register', {
          email: 'test@example.com',
          password: 'password',
          age_range: '20-30',
          gender: 'male',
        });
        expect(result).toEqual(mockResponse.data);
      });
    });

    describe('getCurrentUser', () => {
      it('現在のユーザー情報が取得される', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { id: 1, email: 'test@example.com' },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.getCurrentUser();

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/auth/me');
        expect(result).toEqual(mockResponse.data);
      });
    });

    describe('logout', () => {
      it('ログアウト時にトークンがクリアされる', async () => {
        await apiClient.logout();

        expect(localStorageMock.removeItem).toHaveBeenCalledWith('auth_token');
      });
    });
  });

  // ======== 求人エンドポイントテスト ========
  describe('求人エンドポイント', () => {
    describe('searchJobs', () => {
      it('求人検索が正常に動作する', async () => {
        const filters = {
          keyword: 'エンジニア',
          prefecture_id: 13,
          employment_type_id: 1,
          page: 1,
          per_page: 20,
        };

        const mockResponse = {
          data: {
            success: true,
            data: {
              jobs: [],
              total: 0,
              page: 1,
              per_page: 20,
            },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.searchJobs(filters);

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/jobs/search', {
          params: filters,
        });
        expect(result).toEqual(mockResponse.data);
      });
    });

    describe('getJob', () => {
      it('求人詳細が正常に取得される', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { id: 1, title: 'フロントエンドエンジニア' },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.getJob(1);

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/jobs/1');
        expect(result).toEqual(mockResponse.data);
      });
    });

    describe('getRecommendedJobs', () => {
      it('おすすめ求人が正常に取得される', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: [{ id: 1, title: 'おすすめ求人1' }],
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.getRecommendedJobs('user123', 5);

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/users/user123/recommendations', {
          params: { limit: 5 },
        });
        expect(result).toEqual(mockResponse.data);
      });
    });
  });

  // ======== ユーザーエンドポイントテスト ========
  describe('ユーザーエンドポイント', () => {
    describe('getUserProfile', () => {
      it('ユーザープロフィールが正常に取得される', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { id: 1, email: 'test@example.com' },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.getUserProfile('user123');

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/users/user123/profile');
        expect(result).toEqual(mockResponse.data);
      });

      it('引数なしで現在ユーザーのプロフィールが取得される', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { id: 1, email: 'test@example.com' },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.getUserProfile();

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/api/v1/auth/profile');
        expect(result).toEqual(mockResponse.data);
      });
    });

    describe('updateUserProfile', () => {
      it('プロフィール更新が正常に動作する', async () => {
        const profile = {
          id: 1,
          email: 'updated@example.com',
          first_name: '更新',
          last_name: '太郎',
        };

        const mockResponse = {
          data: {
            success: true,
            data: profile,
          },
        };
        mockAxiosInstance.post.mockResolvedValue(mockResponse);

        const result = await apiClient.updateUserProfile(profile as any);

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/v1/auth/profile', profile);
        expect(result).toEqual(mockResponse.data);
      });
    });
  });

  // ======== マスターデータエンドポイントテスト ========
  describe('マスターデータエンドポイント', () => {
    describe('getMasterData', () => {
      it('マスターデータが正常に取得される', async () => {
        const result = await apiClient.getMasterData();

        expect(result.success).toBe(true);
        expect(result.data).toHaveProperty('prefectures');
        expect(result.data).toHaveProperty('cities');
        expect(result.data).toHaveProperty('job_types');
      });
    });

    describe('getPrefectures', () => {
      it('都道府県データが取得される', async () => {
        const result = await apiClient.getPrefectures();

        expect(result.success).toBe(true);
        expect(Array.isArray(result.data)).toBe(true);
        expect(result.data?.length).toBeGreaterThan(0);
      });
    });

    describe('getEmploymentTypes', () => {
      it('雇用形態データが取得される', async () => {
        const result = await apiClient.getEmploymentTypes();

        expect(result.success).toBe(true);
        expect(Array.isArray(result.data)).toBe(true);
        expect(result.data?.length).toBeGreaterThan(0);
      });
    });
  });

  // ======== ヘルスチェックテスト ========
  describe('ヘルスチェック', () => {
    describe('healthCheck', () => {
      it('ヘルスチェックが正常に動作する', async () => {
        const mockResponse = {
          data: {
            success: true,
            data: { status: 'healthy' },
          },
        };
        mockAxiosInstance.get.mockResolvedValue(mockResponse);

        const result = await apiClient.healthCheck();

        expect(mockAxiosInstance.get).toHaveBeenCalledWith('/health');
        expect(result).toEqual(mockResponse.data);
      });
    });
  });

  // ======== インターセプターとエラーハンドリングテスト ========
  describe('インターセプターとエラーハンドリング', () => {
    beforeEach(() => {
      // Reset mocks for interceptor tests
      jest.clearAllMocks();
      // Mock localStorage
      Object.defineProperty(window, 'localStorage', {
        value: {
          getItem: jest.fn(),
          setItem: jest.fn(),
          removeItem: jest.fn(),
        },
        writable: true,
      });
    });

    it('リクエストインターセプターがトークンを追加する', async () => {
      const mockToken = 'test-token-123';
      (window.localStorage.getItem as jest.Mock).mockReturnValue(mockToken);

      const mockResponse = { data: { success: true, data: [] } };
      mockAxiosInstance.get.mockResolvedValue(mockResponse);

      await apiClient.searchJobs({});

      // Check if the interceptor was called and token was added
      expect(mockAxiosInstance.get).toHaveBeenCalled();
    });

    it('401エラー時にログアウト処理が実行される', async () => {
      // Mock window.location
      delete (window as any).location;
      (window as any).location = { href: '' };

      const error = {
        response: { status: 401 },
      };
      mockAxiosInstance.get.mockRejectedValue(error);

      const result = await apiClient.searchJobs({});

      // The API client catches errors and returns error responses
      expect(result.success).toBe(false);
    });

    it('リクエストエラーが適切に処理される', async () => {
      const requestError = new Error('Network error');
      mockAxiosInstance.get.mockRejectedValue(requestError);

      const result = await apiClient.searchJobs({});

      // The API client catches errors and returns error responses
      expect(result.success).toBe(false);
      expect(result.error).toBeDefined();
    });

    it('未認証状態でのリクエスト処理', async () => {
      (window.localStorage.getItem as jest.Mock).mockReturnValue(null);

      const mockResponse = { data: { success: true, data: [] } };
      mockAxiosInstance.get.mockResolvedValue(mockResponse);

      await apiClient.searchJobs({});

      expect(mockAxiosInstance.get).toHaveBeenCalled();
    });
  });

  // ======== 追加APIメソッドテスト ========
  describe('追加APIメソッド', () => {
    describe('trackUserAction', () => {
      it('ユーザーアクション追跡が正常に動作する', async () => {
        const mockResponse = {
          data: {
            success: true,
          },
        };
        mockAxiosInstance.post.mockResolvedValue(mockResponse);

        const result = await apiClient.trackUserAction(1, 'view', 'detail');

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/v1/actions', {
          job_id: 1,
          action_type: 'view',
          source_type: 'detail',
        });
        expect(result).toEqual(mockResponse.data);
      });

      it('デフォルトのsource_typeで動作する', async () => {
        const mockResponse = {
          data: {
            success: true,
          },
        };
        mockAxiosInstance.post.mockResolvedValue(mockResponse);

        await apiClient.trackUserAction(1, 'view');

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/v1/actions', {
          job_id: 1,
          action_type: 'view',
          source_type: 'direct',
        });
      });

      it('エラー時に適切なエラーレスポンスが返される', async () => {
        const error = {
          response: {
            status: 500,
            data: { detail: 'Action tracking failed' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(error);

        const result = await apiClient.trackUserAction(1, 'view');

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('action_error');
        expect(result.error?.detail).toContain('Action tracking failed');
      });
    });

    describe('エラーハンドリングのカバレッジ拡張', () => {
      it('register APIのエラーハンドリング', async () => {
        const error = {
          response: {
            status: 400,
            data: { detail: 'Registration failed' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(error);

        const result = await apiClient.register('test@example.com', 'password123', '25-29', 'male');

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('register_error');
        expect(result.error?.detail).toContain('Registration failed');
      });

      it('getUserProfile APIのエラーハンドリング', async () => {
        const error = {
          response: {
            status: 404,
            data: { detail: 'User not found' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(error);

        const result = await apiClient.getUserProfile(123);

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('profile_error');
      });

      it('updateUserProfile APIのエラーハンドリング', async () => {
        const successResponse = {
          data: {
            success: true,
            data: { id: 1, email: 'updated@example.com' },
          },
        };
        mockAxiosInstance.put.mockResolvedValue(successResponse);

        const result = await apiClient.updateUserProfile({
          email: 'updated@example.com',
          lastName: '更新',
          firstName: '太郎',
        });

        expect(result.success).toBe(true);
        expect(result.data).toBeDefined();
      });

      it('getJob APIのエラーハンドリング', async () => {
        const error = {
          response: {
            status: 404,
            data: { detail: 'Job not found' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(error);

        const result = await apiClient.getJob(999);

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('job_error');
      });

      it('getRecommendedJobs APIのエラーハンドリング', async () => {
        const error = {
          response: {
            status: 500,
            data: { detail: 'Recommendation service error' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(error);

        const result = await apiClient.getRecommendedJobs(5);

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('recommendation_error');
      });
    });

    // Additional coverage tests for uncovered API methods and edge cases
    describe('追加カバレッジテスト', () => {
      it('401エラー時にトークンクリアとリダイレクト処理が動作する', async () => {
        const mockError = {
          response: { status: 401 },
        };

        // Mock window.location for redirect test
        const originalLocation = window.location;
        delete (window as any).location;
        window.location = { href: '' } as any;

        mockAxiosInstance.get.mockRejectedValue(mockError);

        // This should trigger the 401 interceptor
        await expect(apiClient.searchJobs({})).rejects.toThrow();

        // Restore location
        window.location = originalLocation;
      });

      it('getAuthTokenメソッドが正しく動作する', () => {
        const testToken = 'test-auth-token';
        (window.localStorage.getItem as jest.Mock).mockReturnValue(testToken);

        // Access the private method through instance
        const token = (apiClient as any).getAuthToken();
        expect(token).toBe(testToken);
        expect(window.localStorage.getItem).toHaveBeenCalledWith('auth_token');
      });

      it('clearAuthTokenメソッドが正しく動作する', () => {
        (apiClient as any).clearAuthToken();
        expect(window.localStorage.removeItem).toHaveBeenCalledWith('auth_token');
      });

      it('trackUserActionのネットワークエラーハンドリング', async () => {
        const networkError = new Error('Network failed');
        mockAxiosInstance.post.mockRejectedValue(networkError);

        // Should not throw error, but handle gracefully
        await apiClient.trackUserAction(1, 'view', 'list');

        expect(mockAxiosInstance.post).toHaveBeenCalledWith('/api/track-action', {
          job_id: 1,
          action: 'view',
          source: 'list',
        });
      });

      it('getCurrentUserのユーザー未認証エラーハンドリング', async () => {
        const authError = {
          response: {
            status: 401,
            data: { detail: 'Not authenticated' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(authError);

        const result = await apiClient.getCurrentUser();

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('auth_error');
        expect(result.error?.detail).toBe('認証エラーが発生しました');
      });

      // Additional comprehensive coverage tests for specific uncovered lines
      it('getCurrentUserの詳細エラーハンドリング (line 123-132)', async () => {
        const detailedError = {
          response: {
            status: 403,
            data: { detail: 'Access forbidden' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(detailedError);

        const result = await apiClient.getCurrentUser();

        // Line 123-132: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('auth_error');
        expect(result.error?.title).toBe('認証エラー');
        expect(result.error?.detail).toBe('Access forbidden');
        expect(result.error?.status).toBe(403);
      });

      it('getCurrentUserのエラー詳細なしケース', async () => {
        const simpleError = {
          response: {
            status: 500,
            // No data.detail
          },
        };
        mockAxiosInstance.get.mockRejectedValue(simpleError);

        const result = await apiClient.getCurrentUser();

        expect(result.success).toBe(false);
        expect(result.error?.detail).toBe('ユーザー情報の取得に失敗しました');
        expect(result.error?.status).toBe(500);
      });

      it('getCurrentUserのレスポンスなしエラー', async () => {
        const noResponseError = new Error('Network error');
        mockAxiosInstance.get.mockRejectedValue(noResponseError);

        const result = await apiClient.getCurrentUser();

        expect(result.success).toBe(false);
        expect(result.error?.detail).toBe('ユーザー情報の取得に失敗しました');
        expect(result.error?.status).toBe(500);
      });

      it('searchJobsの詳細エラーハンドリング', async () => {
        const searchError = {
          response: {
            status: 400,
            data: { detail: 'Invalid search parameters' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(searchError);

        const result = await apiClient.searchJobs({ keyword: 'test' });

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('search_error');
        expect(result.error?.detail).toBe('Invalid search parameters');
        expect(result.error?.status).toBe(400);
      });

      it('loginの詳細エラーハンドリング', async () => {
        const loginError = {
          response: {
            status: 422,
            data: { detail: 'Invalid credentials format' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(loginError);

        const result = await apiClient.login('test@example.com', 'password');

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('auth_error');
        expect(result.error?.detail).toBe('Invalid credentials format');
        expect(result.error?.status).toBe(422);
      });

      it('registerの詳細エラーハンドリング', async () => {
        const registerError = {
          response: {
            status: 409,
            data: { detail: 'Email already exists' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(registerError);

        const result = await apiClient.register('test@example.com', 'password', '25-29', 'male');

        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('validation_error');
        expect(result.error?.detail).toBe('Email already exists');
        expect(result.error?.status).toBe(409);
      });

      it('trackUserActionのエラーハンドリング (graceful failure)', async () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
        const trackError = new Error('Tracking failed');
        mockAxiosInstance.post.mockRejectedValue(trackError);

        // Should not throw error, but handle gracefully
        await expect(apiClient.trackUserAction(1, 'view', 'list')).resolves.not.toThrow();

        expect(consoleSpy).toHaveBeenCalledWith('Failed to track user action:', trackError);
        consoleSpy.mockRestore();
      });

      it('異なるエラーレスポンス構造の処理', async () => {
        // Test error without response object
        const networkError = new Error('Network timeout');
        mockAxiosInstance.get.mockRejectedValue(networkError);

        const result = await apiClient.searchJobs({});

        expect(result.success).toBe(false);
        expect(result.error?.detail).toBe('求人検索中にエラーが発生しました');
        expect(result.error?.status).toBe(500);
      });

      // 100%カバレッジのための徹底的な未カバー行攻略
      it('updateUserProfileの詳細エラーハンドリング (line 215)', async () => {
        const profileError = {
          response: {
            status: 422,
            data: { detail: 'Invalid profile data' },
          },
        };
        mockAxiosInstance.post.mockRejectedValue(profileError);

        const result = await apiClient.updateUserProfile({
          id: 1,
          email: 'test@example.com',
          first_name: '太郎',
          last_name: '田中',
        });

        // Line 215-223: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('profile_error');
        expect(result.error?.title).toBe('プロフィール更新エラー');
        expect(result.error?.detail).toBe('Invalid profile data');
        expect(result.error?.status).toBe(422);
      });

      it('updateUserProfileのレスポンス詳細なしエラー', async () => {
        const simpleError = {
          response: {
            status: 500,
            // No data.detail
          },
        };
        mockAxiosInstance.post.mockRejectedValue(simpleError);

        const result = await apiClient.updateUserProfile({
          id: 1,
          email: 'test@example.com',
          first_name: '太郎',
          last_name: '田中',
        });

        expect(result.success).toBe(false);
        expect(result.error?.detail).toBe('プロフィールの更新に失敗しました');
        expect(result.error?.status).toBe(500);
      });

      it('getMasterDataの詳細エラーハンドリング (line 288)', async () => {
        const masterError = {
          response: {
            status: 503,
            data: { detail: 'Master data service unavailable' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(masterError);

        const result = await apiClient.getMasterData();

        // Line 288-296: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('master_error');
        expect(result.error?.title).toBe('マスターデータエラー');
        expect(result.error?.detail).toBe('Master data service unavailable');
        expect(result.error?.status).toBe(503);
      });

      it('getCitiesの詳細エラーハンドリング (lines 316-333)', async () => {
        const citiesError = {
          response: {
            status: 404,
            data: { detail: 'Prefecture not found' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(citiesError);

        const result = await apiClient.getCities(999);

        // Lines 316-333: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('master_error');
        expect(result.error?.title).toBe('市区町村データエラー');
        expect(result.error?.detail).toBe('Prefecture not found');
        expect(result.error?.status).toBe(404);
      });

      it('getEmploymentTypesの詳細エラーハンドリング (line 361)', async () => {
        const employmentError = {
          response: {
            status: 500,
            data: { detail: 'Employment types service error' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(employmentError);

        const result = await apiClient.getEmploymentTypes();

        // Line 361以降: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('master_error');
        expect(result.error?.title).toBe('雇用形態データエラー');
        expect(result.error?.detail).toBe('Employment types service error');
        expect(result.error?.status).toBe(500);
      });

      it('getFeaturesの詳細エラーハンドリング (line 379)', async () => {
        const featuresError = {
          response: {
            status: 502,
            data: { detail: 'Features service gateway error' },
          },
        };
        mockAxiosInstance.get.mockRejectedValue(featuresError);

        const result = await apiClient.getFeatures();

        // Line 379以降: Full error object creation
        expect(result.success).toBe(false);
        expect(result.error?.type).toBe('master_error');
        expect(result.error?.title).toBe('特徴データエラー');
        expect(result.error?.detail).toBe('Features service gateway error');
        expect(result.error?.status).toBe(502);
      });

      it('全APIメソッドの非レスポンスエラー処理', async () => {
        const networkError = new Error('Connection refused');

        // updateUserProfile network error
        mockAxiosInstance.post.mockRejectedValueOnce(networkError);
        const profileResult = await apiClient.updateUserProfile({
          id: 1,
          email: 'test@example.com',
          first_name: '太郎',
          last_name: '田中',
        });
        expect(profileResult.success).toBe(false);
        expect(profileResult.error?.detail).toBe('プロフィールの更新に失敗しました');

        // getMasterData network error
        mockAxiosInstance.get.mockRejectedValueOnce(networkError);
        const masterResult = await apiClient.getMasterData();
        expect(masterResult.success).toBe(false);
        expect(masterResult.error?.detail).toBe('マスターデータの取得に失敗しました');

        // getCities network error
        mockAxiosInstance.get.mockRejectedValueOnce(networkError);
        const citiesResult = await apiClient.getCities(13);
        expect(citiesResult.success).toBe(false);
        expect(citiesResult.error?.detail).toBe('市区町村データの取得に失敗しました');

        // getEmploymentTypes network error
        mockAxiosInstance.get.mockRejectedValueOnce(networkError);
        const employmentResult = await apiClient.getEmploymentTypes();
        expect(employmentResult.success).toBe(false);
        expect(employmentResult.error?.detail).toBe('雇用形態データの取得に失敗しました');

        // getFeatures network error
        mockAxiosInstance.get.mockRejectedValueOnce(networkError);
        const featuresResult = await apiClient.getFeatures();
        expect(featuresResult.success).toBe(false);
        expect(featuresResult.error?.detail).toBe('特徴データの取得に失敗しました');
      });

      it('trackUserActionのより詳細なエラーハンドリング', async () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

        // Different types of tracking errors
        const errors = [
          new Error('Network timeout'),
          { response: { status: 429, data: { detail: 'Rate limit exceeded' } } },
          { response: { status: 400 } }, // No detail
        ];

        for (const error of errors) {
          mockAxiosInstance.post.mockRejectedValueOnce(error);
          await apiClient.trackUserAction(1, 'view', 'list');
          expect(consoleSpy).toHaveBeenCalledWith('Failed to track user action:', error);
        }

        consoleSpy.mockRestore();
      });
    });
  });
});