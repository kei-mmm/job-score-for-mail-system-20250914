import axios, { AxiosInstance, AxiosResponse } from 'axios';
import { ApiResponse, SearchFilters, SearchResults, Job, User, UserProfile } from '@/types';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
      timeout: 10000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        const token = this.getAuthToken();
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    // Response interceptor
    this.client.interceptors.response.use(
      (response: AxiosResponse) => {
        return response;
      },
      (error) => {
        if (error.response?.status === 401) {
          this.clearAuthToken();
          if (typeof window !== 'undefined') {
            window.location.href = '/login';
          }
        }
        return Promise.reject(error);
      }
    );
  }

  private getAuthToken(): string | null {
    if (typeof window === 'undefined') return null;
    return localStorage.getItem('auth_token');
  }

  private setAuthToken(token: string): void {
    if (typeof window === 'undefined') return;
    localStorage.setItem('auth_token', token);
  }

  private clearAuthToken(): void {
    if (typeof window === 'undefined') return;
    localStorage.removeItem('auth_token');
  }

  // Auth endpoints
  async login(email: string, password: string): Promise<ApiResponse<{ access_token: string; user: User }>> {
    try {
      const response = await this.client.post('/api/v1/auth/login', {
        email,
        password,
      });

      if (response.data.success && response.data.data?.access_token) {
        this.setAuthToken(response.data.data.access_token);
      }

      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'login_error',
          title: 'ログインエラー',
          detail: error.response?.data?.detail || 'ログインに失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async register(email: string, password: string, age_range?: string, gender?: string): Promise<ApiResponse<User>> {
    try {
      const response = await this.client.post('/api/v1/auth/register', {
        email,
        password,
        age_range,
        gender,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'register_error',
          title: '登録エラー',
          detail: error.response?.data?.detail || '登録に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async logout(): Promise<void> {
    this.clearAuthToken();
  }

  async getCurrentUser(): Promise<ApiResponse<User>> {
    try {
      const response = await this.client.get('/api/v1/auth/me');
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'auth_error',
          title: '認証エラー',
          detail: error.response?.data?.detail || 'ユーザー情報の取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Job endpoints
  async searchJobs(filters: SearchFilters & { page?: number; per_page?: number }): Promise<ApiResponse<SearchResults>> {
    try {
      const response = await this.client.get('/api/v1/jobs/search', {
        params: filters,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'search_error',
          title: '検索エラー',
          detail: error.response?.data?.detail || '求人検索に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getJob(jobId: number): Promise<ApiResponse<Job>> {
    try {
      const response = await this.client.get(`/api/v1/jobs/${jobId}`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'job_error',
          title: '求人取得エラー',
          detail: error.response?.data?.detail || '求人情報の取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getRecommendedJobs(userId: string, limit: number = 10): Promise<ApiResponse<Job[]>> {
    try {
      const response = await this.client.get(`/api/v1/users/${userId}/recommendations`, {
        params: { limit },
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'recommendation_error',
          title: 'おすすめ求人エラー',
          detail: error.response?.data?.detail || 'おすすめ求人の取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // User endpoints
  async getUserProfile(userId?: string): Promise<ApiResponse<UserProfile>> {
    try {
      const endpoint = userId ? `/api/v1/users/${userId}/profile` : '/api/v1/auth/profile';
      const response = await this.client.get(endpoint);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'profile_error',
          title: 'プロフィールエラー',
          detail: error.response?.data?.detail || 'プロフィール情報の取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async updateUserProfile(profile: UserProfile): Promise<ApiResponse<UserProfile>> {
    try {
      const response = await this.client.post('/api/v1/auth/profile', profile);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'profile_error',
          title: 'プロフィール更新エラー',
          detail: error.response?.data?.detail || 'プロフィールの更新に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async trackUserAction(jobId: number, actionType: string, sourceType: string = 'direct'): Promise<ApiResponse<void>> {
    try {
      const response = await this.client.post('/api/v1/actions', {
        job_id: jobId,
        action_type: actionType,
        source_type: sourceType,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'action_error',
          title: 'アクショントラッキングエラー',
          detail: error.response?.data?.detail || 'アクションの記録に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Master data endpoints
  async getMasterData(): Promise<ApiResponse<{
    prefectures: Array<{ id: number; name: string }>;
    cities: Array<{ id: number; name: string; prefecture_id: number }>;
    job_types: Array<{ id: number; name: string }>;
  }>> {
    try {
      const [prefecturesResponse, employmentTypesResponse] = await Promise.all([
        this.getPrefectures(),
        this.getEmploymentTypes()
      ]);

      // 基本的な市区町村データ（実際にはより多くの都市データが必要）
      const cities = [
        { id: 1, name: '千代田区', prefecture_id: 13 },
        { id: 2, name: '中央区', prefecture_id: 13 },
        { id: 3, name: '港区', prefecture_id: 13 },
        { id: 4, name: '新宿区', prefecture_id: 13 },
        { id: 5, name: '大阪市中央区', prefecture_id: 27 },
        { id: 6, name: '大阪市北区', prefecture_id: 27 },
      ];

      // 基本的な職種データ（実際にはAPIから取得）
      const job_types = [
        { id: 1, name: 'フロントエンドエンジニア' },
        { id: 2, name: 'バックエンドエンジニア' },
        { id: 3, name: 'フルスタックエンジニア' },
        { id: 4, name: 'デザイナー' },
        { id: 5, name: 'プロダクトマネージャー' },
      ];

      return {
        success: true,
        data: {
          prefectures: prefecturesResponse.success ? prefecturesResponse.data || [] : [],
          cities,
          job_types,
        },
      };
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'master_error',
          title: 'マスターデータエラー',
          detail: error.response?.data?.detail || 'マスターデータの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getPrefectures(): Promise<ApiResponse<any[]>> {
    try {
      // 開発用のサンプルデータを返す
      const prefectures = [
        { id: 13, name: '東京都' },
        { id: 27, name: '大阪府' },
        { id: 14, name: '神奈川県' },
        { id: 23, name: '愛知県' },
        { id: 40, name: '福岡県' },
      ];

      return {
        success: true,
        data: prefectures,
      };
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'master_error',
          title: 'マスターデータエラー',
          detail: error.response?.data?.detail || '都道府県データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getCities(prefectureId: number): Promise<ApiResponse<any[]>> {
    try {
      const response = await this.client.get(`/api/v1/master/prefectures/${prefectureId}/cities`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'master_error',
          title: 'マスターデータエラー',
          detail: error.response?.data?.detail || '市区町村データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getEmploymentTypes(): Promise<ApiResponse<any[]>> {
    try {
      // 開発用のサンプルデータを返す
      const employmentTypes = [
        { id: 1, name: '正社員' },
        { id: 2, name: '契約社員' },
        { id: 3, name: '派遣社員' },
        { id: 4, name: 'アルバイト・パート' },
        { id: 5, name: 'フリーランス' },
      ];

      return {
        success: true,
        data: employmentTypes,
      };
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'master_error',
          title: 'マスターデータエラー',
          detail: error.response?.data?.detail || '雇用形態データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Applications endpoints
  async getApplications(userId?: string): Promise<ApiResponse<any[]>> {
    try {
      const endpoint = userId ? `/api/v1/users/${userId}/applications` : '/api/v1/applications';
      const response = await this.client.get(endpoint);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'application_error',
          title: '応募履歴エラー',
          detail: error.response?.data?.detail || '応募履歴の取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async applyToJob(jobId: number): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.post(`/api/v1/applications/${jobId}/apply`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'application_error',
          title: '応募エラー',
          detail: error.response?.data?.detail || '求人への応募に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async updateApplicationStatus(applicationId: number, status: string): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.patch(`/api/v1/applications/${applicationId}/status`, {
        status,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'application_error',
          title: '応募状況更新エラー',
          detail: error.response?.data?.detail || '応募状況の更新に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Favorites endpoints
  async getFavorites(userId?: string): Promise<ApiResponse<any[]>> {
    try {
      const endpoint = userId ? `/api/v1/users/${userId}/favorites` : '/api/v1/favorites';
      const response = await this.client.get(endpoint);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'favorite_error',
          title: 'お気に入りエラー',
          detail: error.response?.data?.detail || 'お気に入りの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async addToFavorites(jobId: number): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.post(`/api/v1/favorites/${jobId}`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'favorite_error',
          title: 'お気に入り追加エラー',
          detail: error.response?.data?.detail || 'お気に入りへの追加に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async removeFromFavorites(jobId: number): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.delete(`/api/v1/favorites/${jobId}`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'favorite_error',
          title: 'お気に入り削除エラー',
          detail: error.response?.data?.detail || 'お気に入りからの削除に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Admin endpoints
  async getAdminJobs(page?: number, per_page?: number): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.get('/api/v1/admin/jobs', {
        params: { page, per_page },
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'admin_error',
          title: '管理者求人エラー',
          detail: error.response?.data?.detail || '求人管理データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getAdminUsers(page?: number, per_page?: number): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.get('/api/v1/admin/users', {
        params: { page, per_page },
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'admin_error',
          title: '管理者ユーザーエラー',
          detail: error.response?.data?.detail || 'ユーザー管理データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  async getAdminAnalytics(): Promise<ApiResponse<any>> {
    try {
      const response = await this.client.get('/api/v1/admin/analytics');
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'admin_error',
          title: '管理者分析エラー',
          detail: error.response?.data?.detail || '分析データの取得に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }

  // Health check
  async healthCheck(): Promise<ApiResponse<{ status: string }>> {
    try {
      const response = await this.client.get('/health');
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: {
          type: 'health_error',
          title: 'ヘルスチェックエラー',
          detail: error.response?.data?.detail || 'サーバーとの接続に失敗しました',
          status: error.response?.status || 500,
        },
      };
    }
  }
}

export const apiClient = new ApiClient();
export default apiClient;