/**
 * Favorites Page テスト - お気に入り一覧ページの包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter } from 'next/navigation';
import FavoritesPage from '../page';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';

// Mock Next.js hooks
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
}));

// Mock useAuth hook
jest.mock('@/hooks/useAuth', () => ({
  useAuth: jest.fn(),
}));

// Mock API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    getFavorites: jest.fn(),
    removeFromFavorites: jest.fn(),
    applyToJob: jest.fn(),
  },
}));

const mockUseRouter = useRouter as jest.MockedFunction<typeof useRouter>;
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

const mockPush = jest.fn();

const mockFavorites = [
  {
    id: 1,
    user_id: 1,
    job_id: 101,
    added_at: '2024-01-15T10:00:00Z',
    job: {
      id: 101,
      title: 'フロントエンド開発者',
      company: '株式会社テクノロジー',
      location: '東京都',
      employment_type: 'full_time' as const,
      salary_min: 400000,
      salary_max: 600000,
      description: 'React/TypeScriptを使用した開発業務',
      requirements: 'React経験2年以上',
      benefits: '各種社会保険完備',
      posted_at: '2024-01-10T09:00:00Z',
      expires_at: '2024-02-10T23:59:59Z',
      is_active: true,
    },
  },
  {
    id: 2,
    user_id: 1,
    job_id: 102,
    added_at: '2024-01-12T14:30:00Z',
    job: {
      id: 102,
      title: 'バックエンド開発者',
      company: '株式会社システム',
      location: '大阪府',
      employment_type: 'contract' as const,
      salary_min: 500000,
      salary_max: 800000,
      description: 'API開発とデータベース設計',
      requirements: 'Node.js経験3年以上',
      benefits: 'リモートワーク可',
      posted_at: '2024-01-05T12:00:00Z',
      expires_at: '2024-02-05T23:59:59Z',
      is_active: true,
    },
  },
  {
    id: 3,
    user_id: 1,
    job_id: 103,
    added_at: '2024-01-08T16:45:00Z',
    job: {
      id: 103,
      title: 'DevOpsエンジニア',
      company: '株式会社クラウド',
      location: '福岡県',
      employment_type: 'full_time' as const,
      salary_min: 600000,
      salary_max: 900000,
      description: 'AWS/Kubernetesを使用したインフラ構築',
      requirements: 'AWS認定資格必須',
      benefits: '年俸制・賞与あり',
      posted_at: '2024-01-01T08:00:00Z',
      expires_at: '2024-01-31T23:59:59Z',
      is_active: true,
    },
  },
];

describe('Favorites Page', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();

    mockUseRouter.mockReturnValue({
      push: mockPush,
      replace: jest.fn(),
      back: jest.fn(),
      forward: jest.fn(),
      refresh: jest.fn(),
      prefetch: jest.fn(),
    } as any);

    mockUseAuth.mockReturnValue({
      user: { id: 1, email: 'test@example.com' },
      isAuthenticated: true,
      isLoading: false,
      login: jest.fn(),
      register: jest.fn(),
      logout: jest.fn(),
      refreshUser: jest.fn(),
    });
  });

  describe('Page Loading and Authentication', () => {
    it('should redirect to login when not authenticated', () => {
      mockUseAuth.mockReturnValue({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });

      render(<FavoritesPage />);

      expect(mockPush).toHaveBeenCalledWith('/login');
    });

    it('should show loading state while authentication is loading', () => {
      mockUseAuth.mockReturnValue({
        user: null,
        isAuthenticated: false,
        isLoading: true,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });

      render(<FavoritesPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should fetch favorites on mount when authenticated', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(mockApiClient.getFavorites).toHaveBeenCalled();
      });
    });
  });

  describe('Favorites Display', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should render page title and description', async () => {
      render(<FavoritesPage />);

      expect(screen.getByText('お気に入り')).toBeInTheDocument();
      expect(screen.getByText('お気に入りに登録した求人を確認できます。')).toBeInTheDocument();
    });

    it('should display all favorite jobs', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });

    it('should display company names', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('株式会社テクノロジー')).toBeInTheDocument();
        expect(screen.getByText('株式会社システム')).toBeInTheDocument();
        expect(screen.getByText('株式会社クラウド')).toBeInTheDocument();
      });
    });

    it('should display job locations', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('東京都')).toBeInTheDocument();
        expect(screen.getByText('大阪府')).toBeInTheDocument();
        expect(screen.getByText('福岡県')).toBeInTheDocument();
      });
    });

    it('should display employment types', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        const fullTimeElements = screen.getAllByText('正社員');
        expect(fullTimeElements.length).toBe(2); // フロントエンド and DevOps
        expect(screen.getByText('契約社員')).toBeInTheDocument();
      });
    });

    it('should display salary ranges', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('40万円 - 60万円')).toBeInTheDocument();
        expect(screen.getByText('50万円 - 80万円')).toBeInTheDocument();
        expect(screen.getByText('60万円 - 90万円')).toBeInTheDocument();
      });
    });

    it('should display job descriptions', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('React/TypeScriptを使用した開発業務')).toBeInTheDocument();
        expect(screen.getByText('API開発とデータベース設計')).toBeInTheDocument();
        expect(screen.getByText('AWS/Kubernetesを使用したインフラ構築')).toBeInTheDocument();
      });
    });
  });

  describe('Remove from Favorites', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should remove favorite successfully', async () => {
      mockApiClient.removeFromFavorites.mockResolvedValue({
        success: true,
        data: {},
      });

      // Mock the second call to getFavorites after removal
      mockApiClient.getFavorites
        .mockResolvedValueOnce({
          success: true,
          data: mockFavorites,
        })
        .mockResolvedValueOnce({
          success: true,
          data: mockFavorites.filter(fav => fav.id !== 1),
        });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Find and click remove button for first favorite
      const removeButtons = screen.getAllByTitle('お気に入りから削除');
      await user.click(removeButtons[0]);

      expect(mockApiClient.removeFromFavorites).toHaveBeenCalledWith(101);

      await waitFor(() => {
        expect(mockApiClient.getFavorites).toHaveBeenCalledTimes(2);
      });
    });

    it('should handle remove favorite API failure', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.removeFromFavorites.mockRejectedValue(new Error('API Error'));

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const removeButtons = screen.getAllByTitle('お気に入りから削除');
      await user.click(removeButtons[0]);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to remove from favorites:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle unsuccessful remove response', async () => {
      mockApiClient.removeFromFavorites.mockResolvedValue({
        success: false,
        error: {
          type: 'remove_error',
          title: 'エラー',
          detail: 'Remove failed',
          status: 400,
        },
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const removeButtons = screen.getAllByTitle('お気に入りから削除');
      await user.click(removeButtons[0]);

      expect(mockApiClient.removeFromFavorites).toHaveBeenCalledWith(101);

      // Should not refresh favorites on failure
      expect(mockApiClient.getFavorites).toHaveBeenCalledTimes(1);
    });
  });

  describe('Apply to Job', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should apply to job successfully', async () => {
      mockApiClient.applyToJob.mockResolvedValue({
        success: true,
        data: {
          id: 1,
          job_id: 101,
          user_id: 1,
          status: 'applied',
          applied_at: '2024-01-20T10:00:00Z',
        },
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Find and click apply button for first favorite
      const applyButtons = screen.getAllByText('応募する');
      await user.click(applyButtons[0]);

      expect(mockApiClient.applyToJob).toHaveBeenCalledWith(101);
    });

    it('should handle apply to job API failure', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.applyToJob.mockRejectedValue(new Error('API Error'));

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const applyButtons = screen.getAllByText('応募する');
      await user.click(applyButtons[0]);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to apply to job:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle unsuccessful apply response', async () => {
      mockApiClient.applyToJob.mockResolvedValue({
        success: false,
        error: {
          type: 'apply_error',
          title: 'エラー',
          detail: 'Apply failed',
          status: 400,
        },
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const applyButtons = screen.getAllByText('応募する');
      await user.click(applyButtons[0]);

      expect(mockApiClient.applyToJob).toHaveBeenCalledWith(101);
    });
  });

  describe('Empty States', () => {
    it('should display empty state when no favorites exist', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('まだお気に入りに登録した求人がありません')).toBeInTheDocument();
        expect(screen.getByText('気になる求人をお気に入りに登録してみましょう！')).toBeInTheDocument();
      });
    });

    it('should show explore jobs button in empty state', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        const exploreButton = screen.getByText('求人を探す');
        expect(exploreButton).toBeInTheDocument();
      });

      const exploreButton = screen.getByText('求人を探す');
      await user.click(exploreButton);

      expect(mockPush).toHaveBeenCalledWith('/jobs');
    });
  });

  describe('Error Handling', () => {
    it('should handle API failure when fetching favorites', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getFavorites.mockRejectedValue(new Error('API Error'));

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch favorites:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle unsuccessful API response when fetching favorites', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: false,
        error: {
          type: 'fetch_error',
          title: 'エラー',
          detail: 'Failed to fetch favorites',
          status: 500,
        },
      });

      render(<FavoritesPage />);

      await waitFor(() => {
        // Should show empty state when API returns unsuccessful response
        expect(screen.getByText('まだお気に入りに登録した求人がありません')).toBeInTheDocument();
      });
    });
  });

  describe('Loading States', () => {
    it('should show loading state while fetching favorites', () => {
      mockApiClient.getFavorites.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      render(<FavoritesPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should show favorites after loading completes', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });

      render(<FavoritesPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('読み込み中...')).not.toBeInTheDocument();
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });
    });

    it('should show loading spinner during remove operation', async () => {
      let resolveRemove: () => void;
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
      mockApiClient.removeFromFavorites.mockImplementation(
        () =>
          new Promise<any>((resolve) => {
            resolveRemove = () => resolve({ success: true, data: {} });
          })
      );

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const removeButtons = screen.getAllByTitle('お気に入りから削除');
      await user.click(removeButtons[0]);

      // Should show loading state during removal
      expect(removeButtons[0].querySelector('.animate-spin')).toBeInTheDocument();

      resolveRemove!();
      await waitFor(() => {
        expect(removeButtons[0].querySelector('.animate-spin')).not.toBeInTheDocument();
      });
    });

    it('should show loading spinner during apply operation', async () => {
      let resolveApply: () => void;
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
      mockApiClient.applyToJob.mockImplementation(
        () =>
          new Promise<any>((resolve) => {
            resolveApply = () => resolve({ success: true, data: {} });
          })
      );

      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const applyButtons = screen.getAllByText('応募する');
      await user.click(applyButtons[0]);

      // Should show loading state during application
      expect(applyButtons[0].querySelector('.animate-spin')).toBeInTheDocument();

      resolveApply!();
      await waitFor(() => {
        expect(applyButtons[0].querySelector('.animate-spin')).not.toBeInTheDocument();
      });
    });
  });

  describe('Responsive Design and Accessibility', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should have proper page structure with semantic elements', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByRole('main')).toBeInTheDocument();
        expect(screen.getByRole('heading', { level: 1 })).toBeInTheDocument();
      });
    });

    it('should have accessible favorite cards', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        const removeButtons = screen.getAllByTitle('お気に入りから削除');
        removeButtons.forEach(button => {
          expect(button).toBeInTheDocument();
          expect(button).toHaveAttribute('title', 'お気に入りから削除');
        });

        const applyButtons = screen.getAllByText('応募する');
        applyButtons.forEach(button => {
          expect(button.closest('button')).toBeInTheDocument();
        });
      });
    });

    it('should be keyboard accessible', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const removeButtons = screen.getAllByTitle('お気に入りから削除');
      const applyButtons = screen.getAllByText('応募する');

      // Should be focusable
      removeButtons[0].focus();
      expect(removeButtons[0]).toHaveFocus();

      applyButtons[0].focus();
      expect(applyButtons[0]).toHaveFocus();
    });
  });

  describe('Card Content Display', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should display job requirements', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('React経験2年以上')).toBeInTheDocument();
        expect(screen.getByText('Node.js経験3年以上')).toBeInTheDocument();
        expect(screen.getByText('AWS認定資格必須')).toBeInTheDocument();
      });
    });

    it('should display job benefits', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('各種社会保険完備')).toBeInTheDocument();
        expect(screen.getByText('リモートワーク可')).toBeInTheDocument();
        expect(screen.getByText('年俸制・賞与あり')).toBeInTheDocument();
      });
    });

    it('should display posting dates correctly', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/01/10 投稿')).toBeInTheDocument();
        expect(screen.getByText('2024/01/05 投稿')).toBeInTheDocument();
        expect(screen.getByText('2024/01/01 投稿')).toBeInTheDocument();
      });
    });

    it('should display expiration dates correctly', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/02/10 まで')).toBeInTheDocument();
        expect(screen.getByText('2024/02/05 まで')).toBeInTheDocument();
        expect(screen.getByText('2024/01/31 まで')).toBeInTheDocument();
      });
    });
  });

  describe('Grid Layout', () => {
    beforeEach(() => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: mockFavorites,
      });
    });

    it('should display favorites in a grid layout', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        const gridContainer = screen.getByText('フロントエンド開発者').closest('.grid');
        expect(gridContainer).toHaveClass('grid');
      });
    });

    it('should have responsive grid classes', async () => {
      render(<FavoritesPage />);

      await waitFor(() => {
        const gridContainer = screen.getByText('フロントエンド開発者').closest('.grid');
        expect(gridContainer).toHaveClass('grid-cols-1', 'md:grid-cols-2', 'lg:grid-cols-3');
      });
    });
  });
});