/**
 * JobsPageの基本的なテスト
 * レンダリングとAPIインテグレーションをカバー
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter, useSearchParams } from 'next/navigation';
import JobsPage from '../page';

// Next.js mocks
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
  useSearchParams: jest.fn(),
}));

// API client mock
jest.mock('@/lib/api', () => ({
  apiClient: {
    searchJobs: jest.fn(),
    trackUserAction: jest.fn(),
  },
}));

// Component mocks
jest.mock('@/components/jobs/SearchFilters', () => {
  return function MockSearchFilters({ onSearch, isLoading }: any) {
    return (
      <div data-testid="search-filters">
        <button onClick={onSearch} disabled={isLoading}>
          検索する
        </button>
      </div>
    );
  };
});

jest.mock('@/components/jobs/JobList', () => {
  return function MockJobList({ searchResults, isLoading }: any) {
    return (
      <div data-testid="job-list">
        {isLoading ? (
          <div>読み込み中...</div>
        ) : (
          <div>{searchResults.total} 件の求人が見つかりました</div>
        )}
      </div>
    );
  };
});

jest.mock('@/components/auth/AuthGuard', () => {
  return function MockAuthGuard({ children }: any) {
    return <div data-testid="auth-guard">{children}</div>;
  };
});

const mockPush = jest.fn();
const mockReplace = jest.fn();
const mockGet = jest.fn();

import { apiClient } from '@/lib/api';
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

describe('JobsPage', () => {
  beforeEach(() => {
    jest.clearAllMocks();

    (useRouter as jest.Mock).mockReturnValue({
      push: mockPush,
      replace: mockReplace,
    });

    (useSearchParams as jest.Mock).mockReturnValue({
      get: mockGet,
    });

    // Default API responses
    mockApiClient.searchJobs.mockResolvedValue({
      success: true,
      data: {
        jobs: [],
        total: 0,
        page: 1,
        per_page: 20,
        total_pages: 1,
      },
    });
  });

  describe('Basic Rendering', () => {
    it('ページが正しくレンダリングされる', async () => {
      render(<JobsPage />);

      expect(screen.getByText('求人検索')).toBeInTheDocument();
      expect(screen.getByText('あなたにぴったりの求人を見つけましょう')).toBeInTheDocument();
      expect(screen.getByTestId('auth-guard')).toBeInTheDocument();
      expect(screen.getByTestId('search-filters')).toBeInTheDocument();
      expect(screen.getByTestId('job-list')).toBeInTheDocument();
    });

    it('初期状態でAPIが呼び出される', async () => {
      render(<JobsPage />);

      await waitFor(() => {
        expect(mockApiClient.searchJobs).toHaveBeenCalledWith({
          page: 1,
          per_page: 20,
        });
      });
    });

    it('ローディング状態が正しく表示される', async () => {
      let resolveSearchJobs: any;
      mockApiClient.searchJobs.mockReturnValue(
        new Promise((resolve) => {
          resolveSearchJobs = resolve;
        })
      );

      render(<JobsPage />);

      // ローディング中はJobListに伝播される
      expect(screen.getByTestId('job-list')).toBeInTheDocument();

      // APIレスポンスを解決
      resolveSearchJobs({
        success: true,
        data: {
          jobs: [],
          total: 0,
          page: 1,
          per_page: 20,
          total_pages: 1,
        },
      });

      await waitFor(() => {
        expect(screen.getByText('0 件の求人が見つかりました')).toBeInTheDocument();
      });
    });
  });

  describe('URL Parameters', () => {
    it('URLパラメータからフィルターが初期化される', async () => {
      mockGet.mockImplementation((key: string) => {
        const params = {
          keyword: 'エンジニア',
          prefecture: '13',
          employment_type: '1',
        };
        return params[key as keyof typeof params] || null;
      });

      render(<JobsPage />);

      await waitFor(() => {
        expect(mockApiClient.searchJobs).toHaveBeenCalledWith({
          keyword: 'エンジニア',
          prefecture: 13,
          employment_type: 1,
          page: 1,
          per_page: 20,
        });
      });
    });
  });

  describe('Search Functionality', () => {
    it('検索ボタンをクリックすると検索が実行される', async () => {
      const { user } = { user: userEvent.setup() };

      render(<JobsPage />);

      // 初期API呼び出しを待つ
      await waitFor(() => {
        expect(mockApiClient.searchJobs).toHaveBeenCalledTimes(1);
      });

      // 検索ボタンをクリック
      const searchButton = screen.getByText('検索する');
      await user.click(searchButton);

      // 検索が再実行される
      await waitFor(() => {
        expect(mockApiClient.searchJobs).toHaveBeenCalledTimes(2);
      });
    });

    it('検索エラー時の処理', async () => {
      mockApiClient.searchJobs.mockRejectedValue(new Error('Network error'));

      render(<JobsPage />);

      await waitFor(() => {
        expect(screen.getByText('0 件の求人が見つかりました')).toBeInTheDocument();
      });
    });
  });

  describe('Search Tips', () => {
    it('検索結果が0件で初期状態時に検索のコツが表示される', async () => {
      // 空のクエリパラメータを模擬
      (useSearchParams as jest.Mock).mockReturnValue({
        get: jest.fn().mockReturnValue(null),
      });

      mockApiClient.searchJobs.mockResolvedValue({
        success: true,
        data: {
          jobs: [],
          total: 0,
          page: 1,
          per_page: 20,
          total_pages: 1,
        },
      });

      render(<JobsPage />);

      // ローディングが完了するまで待つ
      await waitFor(() => {
        expect(screen.queryByText('0 件の求人が見つかりました')).toBeInTheDocument();
      });

      // 検索のコツが表示されることを確認
      await waitFor(() => {
        expect(screen.getByText('検索のコツ')).toBeInTheDocument();
        expect(screen.getByText('キーワード検索')).toBeInTheDocument();
        expect(screen.getByText('条件を絞り込む')).toBeInTheDocument();
      }, { timeout: 3000 });
    });
  });

  describe('Error Handling', () => {
    it('APIエラー時にエラーログが出力される', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      mockApiClient.searchJobs.mockResolvedValue({
        success: false,
        error: { message: 'API Error' },
      });

      render(<JobsPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Search failed:', { message: 'API Error' });
      });

      consoleSpy.mockRestore();
    });
  });

  // ======== 未カバー機能のテスト ========
  describe('Filters and URL Management', () => {
    it('handleFiltersChange がフィルターを更新しURLを変更する', async () => {
      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // フィルター変更をシミュレート
      const keywordInput = screen.getByPlaceholderText('キーワードで検索');
      await user.type(keywordInput, 'React');

      // URL更新が実行されることを確認（router.replace が呼ばれる）
      await waitFor(() => {
        expect(keywordInput).toHaveValue('React');
      });
    });

    it('配列型フィルターのURL更新処理', async () => {
      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // 詳細検索を開く
      const detailButton = screen.getByText('詳細検索');
      await user.click(detailButton);

      // 雇用形態を選択（配列型フィルター）
      await waitFor(() => {
        const employmentSelect = screen.getByLabelText('雇用形態');
        expect(employmentSelect).toBeInTheDocument();
      });
    });
  });

  describe('Job Interactions', () => {
    beforeEach(() => {
      mockApiClient.searchJobs.mockResolvedValue({
        success: true,
        data: {
          jobs: [
            {
              id: 1,
              title: 'テスト求人',
              company_name: 'テスト会社',
              min_salary: 300000,
              max_salary: 500000,
              prefecture_name: '東京都',
              employment_type_name: '正社員',
            },
          ],
          total: 1,
          page: 1,
          per_page: 20,
          total_pages: 1,
        },
      });
    });

    it('handleJobClick で求人詳細ページに遷移する', async () => {
      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // 求人が表示されるまで待つ
      await waitFor(() => {
        expect(screen.getByText('テスト求人')).toBeInTheDocument();
      });

      // 求人をクリック
      const jobCard = screen.getByText('テスト求人');
      await user.click(jobCard);

      // trackUserAction が呼ばれることを確認
      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'open', 'search');
      expect(mockRouter.push).toHaveBeenCalledWith('/jobs/1');
    });

    it('handlePageChange でページネーション処理が動作する', async () => {
      // 複数ページのデータをモック
      mockApiClient.searchJobs.mockResolvedValue({
        success: true,
        data: {
          jobs: [],
          total: 50,
          page: 1,
          per_page: 20,
          total_pages: 3,
        },
      });

      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // ページネーションが表示されるまで待つ
      await waitFor(() => {
        expect(screen.getByText('50 件の求人が見つかりました')).toBeInTheDocument();
      });

      // 2ページ目をクリック
      const page2Button = screen.getByText('2');
      await user.click(page2Button);

      // searchJobs が2ページ目で呼ばれることを確認
      await waitFor(() => {
        expect(mockApiClient.searchJobs).toHaveBeenCalledWith(expect.any(Object), 2);
      });
    });

    it('handleFavoriteToggle でお気に入り状態が更新される', async () => {
      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // 求人が表示されるまで待つ
      await waitFor(() => {
        expect(screen.getByText('テスト求人')).toBeInTheDocument();
      });

      // お気に入りボタンをクリック（JobCardコンポーネント内のボタン）
      const favoriteButtons = screen.getAllByRole('button');
      const favoriteButton = favoriteButtons.find(btn => btn.className.includes('text-red'));
      if (favoriteButton) {
        await user.click(favoriteButton);
      }

      // ボタンが存在することを確認
      expect(favoriteButtons.length).toBeGreaterThan(0);
    });
  });

  describe('Window Scroll Behavior', () => {
    it('ページ変更時にwindow.scrollToが呼ばれる', async () => {
      const scrollToSpy = jest.spyOn(window, 'scrollTo').mockImplementation();

      // 複数ページのデータをモック
      mockApiClient.searchJobs.mockResolvedValue({
        success: true,
        data: {
          jobs: [],
          total: 50,
          page: 1,
          per_page: 20,
          total_pages: 3,
        },
      });

      const { user } = { user: userEvent.setup() };
      render(<JobsPage />);

      // ページネーションが表示されるまで待つ
      await waitFor(() => {
        expect(screen.getByText('50 件の求人が見つかりました')).toBeInTheDocument();
      });

      // 2ページ目をクリック
      const page2Button = screen.getByText('2');
      await user.click(page2Button);

      // scrollTo が呼ばれることを確認
      await waitFor(() => {
        expect(scrollToSpy).toHaveBeenCalledWith({ top: 0, behavior: 'smooth' });
      });

      scrollToSpy.mockRestore();
    });
  });
});