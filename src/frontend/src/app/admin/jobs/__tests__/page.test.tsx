/**
 * Admin Jobs Page テスト - 管理者求人管理ページの包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter } from 'next/navigation';
import AdminJobsPage from '../page';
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
    getAdminJobs: jest.fn(),
    updateJobStatus: jest.fn(),
    deleteJob: jest.fn(),
  },
}));

const mockUseRouter = useRouter as jest.MockedFunction<typeof useRouter>;
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

const mockPush = jest.fn();

const mockJobs = [
  {
    id: 1,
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
    application_count: 15,
    view_count: 120,
  },
  {
    id: 2,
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
    is_active: false,
    application_count: 8,
    view_count: 95,
  },
  {
    id: 3,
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
    application_count: 22,
    view_count: 180,
  },
];

// Mock window.confirm
const mockConfirm = jest.fn();
Object.defineProperty(window, 'confirm', {
  value: mockConfirm,
});

describe('Admin Jobs Page', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
    mockConfirm.mockClear();

    mockUseRouter.mockReturnValue({
      push: mockPush,
      replace: jest.fn(),
      back: jest.fn(),
      forward: jest.fn(),
      refresh: jest.fn(),
      prefetch: jest.fn(),
    } as any);

    mockUseAuth.mockReturnValue({
      user: { id: 1, email: 'admin@example.com', role: 'admin' },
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

      render(<AdminJobsPage />);

      expect(mockPush).toHaveBeenCalledWith('/login');
    });

    it('should redirect to home when not admin', () => {
      mockUseAuth.mockReturnValue({
        user: { id: 1, email: 'user@example.com', role: 'user' },
        isAuthenticated: true,
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });

      render(<AdminJobsPage />);

      expect(mockPush).toHaveBeenCalledWith('/');
    });

    it('should fetch jobs on mount when authenticated as admin', async () => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(mockApiClient.getAdminJobs).toHaveBeenCalled();
      });
    });
  });

  describe('Jobs Display', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should render page title and create button', async () => {
      render(<AdminJobsPage />);

      expect(screen.getByText('求人管理')).toBeInTheDocument();
      expect(screen.getByText('新規求人作成')).toBeInTheDocument();
    });

    it('should display all jobs in table format', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });

    it('should display job details', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        // Companies
        expect(screen.getByText('株式会社テクノロジー')).toBeInTheDocument();
        expect(screen.getByText('株式会社システム')).toBeInTheDocument();
        expect(screen.getByText('株式会社クラウド')).toBeInTheDocument();

        // Locations
        expect(screen.getByText('東京都')).toBeInTheDocument();
        expect(screen.getByText('大阪府')).toBeInTheDocument();
        expect(screen.getByText('福岡県')).toBeInTheDocument();

        // Employment types
        const fullTimeElements = screen.getAllByText('正社員');
        expect(fullTimeElements.length).toBe(2);
        expect(screen.getByText('契約社員')).toBeInTheDocument();
      });
    });

    it('should display application and view counts', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('15件')).toBeInTheDocument(); // Application count
        expect(screen.getByText('8件')).toBeInTheDocument();
        expect(screen.getByText('22件')).toBeInTheDocument();

        expect(screen.getByText('120回')).toBeInTheDocument(); // View count
        expect(screen.getByText('95回')).toBeInTheDocument();
        expect(screen.getByText('180回')).toBeInTheDocument();
      });
    });

    it('should display status badges with correct styling', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        const activeStatuses = screen.getAllByText('公開中');
        expect(activeStatuses.length).toBe(2);
        activeStatuses.forEach(status => {
          expect(status).toHaveClass('bg-green-100', 'text-green-800');
        });

        const inactiveStatus = screen.getByText('非公開');
        expect(inactiveStatus).toHaveClass('bg-red-100', 'text-red-800');
      });
    });

    it('should display posted and expiry dates', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/01/10')).toBeInTheDocument();
        expect(screen.getByText('2024/01/05')).toBeInTheDocument();
        expect(screen.getByText('2024/01/01')).toBeInTheDocument();

        expect(screen.getByText('2024/02/10')).toBeInTheDocument();
        expect(screen.getByText('2024/02/05')).toBeInTheDocument();
        expect(screen.getByText('2024/01/31')).toBeInTheDocument();
      });
    });
  });

  describe('Job Status Management', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should toggle job status from active to inactive', async () => {
      mockApiClient.updateJobStatus.mockResolvedValue({
        success: true,
        data: { ...mockJobs[0], is_active: false },
      });

      // Mock the second call after status update
      mockApiClient.getAdminJobs
        .mockResolvedValueOnce({
          success: true,
          data: mockJobs,
        })
        .mockResolvedValueOnce({
          success: true,
          data: mockJobs.map(job =>
            job.id === 1 ? { ...job, is_active: false } : job
          ),
        });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Find the status toggle button for the first job (active)
      const statusButtons = screen.getAllByText('公開中');
      await user.click(statusButtons[0]);

      expect(mockApiClient.updateJobStatus).toHaveBeenCalledWith(1, false);

      await waitFor(() => {
        expect(mockApiClient.getAdminJobs).toHaveBeenCalledTimes(2);
      });
    });

    it('should toggle job status from inactive to active', async () => {
      mockApiClient.updateJobStatus.mockResolvedValue({
        success: true,
        data: { ...mockJobs[1], is_active: true },
      });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
      });

      // Find the status toggle button for the inactive job
      const inactiveStatus = screen.getByText('非公開');
      await user.click(inactiveStatus);

      expect(mockApiClient.updateJobStatus).toHaveBeenCalledWith(2, true);
    });

    it('should handle status update API failure', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.updateJobStatus.mockRejectedValue(new Error('API Error'));

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const statusButtons = screen.getAllByText('公開中');
      await user.click(statusButtons[0]);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to update job status:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Job Deletion', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should delete job when confirmed', async () => {
      mockConfirm.mockReturnValue(true);
      mockApiClient.deleteJob.mockResolvedValue({
        success: true,
        data: {},
      });

      // Mock the second call after deletion
      mockApiClient.getAdminJobs
        .mockResolvedValueOnce({
          success: true,
          data: mockJobs,
        })
        .mockResolvedValueOnce({
          success: true,
          data: mockJobs.filter(job => job.id !== 1),
        });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Find and click delete button for first job
      const deleteButtons = screen.getAllByText('削除');
      await user.click(deleteButtons[0]);

      expect(mockConfirm).toHaveBeenCalledWith('この求人を削除してもよろしいですか？');
      expect(mockApiClient.deleteJob).toHaveBeenCalledWith(1);

      await waitFor(() => {
        expect(mockApiClient.getAdminJobs).toHaveBeenCalledTimes(2);
      });
    });

    it('should not delete job when not confirmed', async () => {
      mockConfirm.mockReturnValue(false);

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const deleteButtons = screen.getAllByText('削除');
      await user.click(deleteButtons[0]);

      expect(mockConfirm).toHaveBeenCalled();
      expect(mockApiClient.deleteJob).not.toHaveBeenCalled();
    });

    it('should handle delete API failure', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockConfirm.mockReturnValue(true);
      mockApiClient.deleteJob.mockRejectedValue(new Error('API Error'));

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const deleteButtons = screen.getAllByText('削除');
      await user.click(deleteButtons[0]);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to delete job:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Job Creation and Editing', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should navigate to create job page when create button is clicked', async () => {
      render(<AdminJobsPage />);

      const createButton = screen.getByText('新規求人作成');
      expect(createButton.closest('a')).toHaveAttribute('href', '/admin/jobs/create');
    });

    it('should navigate to edit job page when edit button is clicked', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const editButtons = screen.getAllByText('編集');
      expect(editButtons[0].closest('a')).toHaveAttribute('href', '/admin/jobs/1/edit');
      expect(editButtons[1].closest('a')).toHaveAttribute('href', '/admin/jobs/2/edit');
      expect(editButtons[2].closest('a')).toHaveAttribute('href', '/admin/jobs/3/edit');
    });

    it('should navigate to job detail page when view button is clicked', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const viewButtons = screen.getAllByText('詳細');
      expect(viewButtons[0].closest('a')).toHaveAttribute('href', '/admin/jobs/1');
      expect(viewButtons[1].closest('a')).toHaveAttribute('href', '/admin/jobs/2');
      expect(viewButtons[2].closest('a')).toHaveAttribute('href', '/admin/jobs/3');
    });
  });

  describe('Filtering and Search', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should show all jobs by default', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });

    it('should filter jobs by active status', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const activeFilter = screen.getByText('公開中のみ').closest('button');
      await user.click(activeFilter!);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
        expect(screen.queryByText('バックエンド開発者')).not.toBeInTheDocument();
      });
    });

    it('should filter jobs by inactive status', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
      });

      const inactiveFilter = screen.getByText('非公開のみ').closest('button');
      await user.click(inactiveFilter!);

      await waitFor(() => {
        expect(screen.queryByText('フロントエンド開発者')).not.toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.queryByText('DevOpsエンジニア')).not.toBeInTheDocument();
      });
    });

    it('should search jobs by title', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('求人タイトルで検索...');
      await user.type(searchInput, 'フロントエンド');

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.queryByText('バックエンド開発者')).not.toBeInTheDocument();
        expect(screen.queryByText('DevOpsエンジニア')).not.toBeInTheDocument();
      });
    });

    it('should search jobs by company', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('株式会社テクノロジー')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('求人タイトルで検索...');
      await user.type(searchInput, 'システム');

      await waitFor(() => {
        expect(screen.queryByText('フロントエンド開発者')).not.toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.queryByText('DevOpsエンジニア')).not.toBeInTheDocument();
      });
    });
  });

  describe('Empty States', () => {
    it('should display empty state when no jobs exist', async () => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('求人がまだありません')).toBeInTheDocument();
        expect(screen.getByText('最初の求人を作成してみましょう！')).toBeInTheDocument();
      });
    });

    it('should display empty message when search returns no results', async () => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('求人タイトルで検索...');
      await user.type(searchInput, '存在しない求人');

      await waitFor(() => {
        expect(screen.getByText('検索条件に一致する求人がありません')).toBeInTheDocument();
      });
    });
  });

  describe('Error Handling', () => {
    it('should handle API failure when fetching jobs', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getAdminJobs.mockRejectedValue(new Error('API Error'));

      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch jobs:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Loading States', () => {
    it('should show loading state while fetching jobs', () => {
      mockApiClient.getAdminJobs.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      render(<AdminJobsPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should show jobs after loading completes', async () => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });

      render(<AdminJobsPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('読み込み中...')).not.toBeInTheDocument();
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });
    });
  });

  describe('Accessibility and Responsive Design', () => {
    beforeEach(() => {
      mockApiClient.getAdminJobs.mockResolvedValue({
        success: true,
        data: mockJobs,
      });
    });

    it('should have proper page structure with semantic elements', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByRole('main')).toBeInTheDocument();
        expect(screen.getByRole('heading', { level: 1 })).toBeInTheDocument();
        expect(screen.getByRole('table')).toBeInTheDocument();
      });
    });

    it('should have accessible table headers', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByRole('columnheader', { name: '求人タイトル' })).toBeInTheDocument();
        expect(screen.getByRole('columnheader', { name: '会社名' })).toBeInTheDocument();
        expect(screen.getByRole('columnheader', { name: 'ステータス' })).toBeInTheDocument();
        expect(screen.getByRole('columnheader', { name: '応募数' })).toBeInTheDocument();
        expect(screen.getByRole('columnheader', { name: '閲覧数' })).toBeInTheDocument();
        expect(screen.getByRole('columnheader', { name: '操作' })).toBeInTheDocument();
      });
    });

    it('should have accessible action buttons', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        const editButtons = screen.getAllByText('編集');
        const deleteButtons = screen.getAllByText('削除');
        const viewButtons = screen.getAllByText('詳細');

        editButtons.forEach(button => {
          expect(button.closest('a')).toBeInTheDocument();
        });

        deleteButtons.forEach(button => {
          expect(button.closest('button')).toBeInTheDocument();
        });

        viewButtons.forEach(button => {
          expect(button.closest('a')).toBeInTheDocument();
        });
      });
    });

    it('should be keyboard accessible', async () => {
      render(<AdminJobsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const searchInput = screen.getByPlaceholderText('求人タイトルで検索...');
      const createButton = screen.getByText('新規求人作成');

      // Should be focusable
      searchInput.focus();
      expect(searchInput).toHaveFocus();

      createButton.focus();
      expect(createButton).toHaveFocus();
    });
  });
});