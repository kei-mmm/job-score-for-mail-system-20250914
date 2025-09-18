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
  async getUserProfile(userId: string): Promise<ApiResponse<UserProfile>> {
    try {
      const response = await this.client.get(`/api/v1/users/${userId}/profile`);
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
  async getPrefectures(): Promise<ApiResponse<any[]>> {
    try {
      const response = await this.client.get('/api/v1/master/prefectures');
      return response.data;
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
      const response = await this.client.get('/api/v1/master/employment-types');
      return response.data;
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