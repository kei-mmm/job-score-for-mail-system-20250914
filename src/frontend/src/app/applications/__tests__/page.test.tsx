/**
 * Applications Page テスト - 応募一覧ページの包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter } from 'next/navigation';
import ApplicationsPage from '../page';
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
    getApplications: jest.fn(),
    updateApplicationStatus: jest.fn(),
  },
}));

const mockUseRouter = useRouter as jest.MockedFunction<typeof useRouter>;
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

const mockPush = jest.fn();

const mockApplications = [
  {
    id: 1,
    job_id: 101,
    user_id: 1,
    status: 'applied' as const,
    applied_at: '2024-01-15T10:00:00Z',
    updated_at: '2024-01-15T10:00:00Z',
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
    job_id: 102,
    user_id: 1,
    status: 'interview_scheduled' as const,
    applied_at: '2024-01-10T14:30:00Z',
    updated_at: '2024-01-16T11:00:00Z',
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
    job_id: 103,
    user_id: 1,
    status: 'withdrawn' as const,
    applied_at: '2024-01-08T16:45:00Z',
    updated_at: '2024-01-18T09:30:00Z',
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

describe('Applications Page', () => {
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

      render(<ApplicationsPage />);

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

      render(<ApplicationsPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should fetch applications on mount when authenticated', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(mockApiClient.getApplications).toHaveBeenCalled();
      });
    });
  });

  describe('Applications Display', () => {
    beforeEach(() => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });
    });

    it('should render page title and description', async () => {
      render(<ApplicationsPage />);

      expect(screen.getByText('応募一覧')).toBeInTheDocument();
      expect(screen.getByText('あなの応募した求人の一覧と状況を確認できます。')).toBeInTheDocument();
    });

    it('should display all applications', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });

    it('should display company names', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('株式会社テクノロジー')).toBeInTheDocument();
        expect(screen.getByText('株式会社システム')).toBeInTheDocument();
        expect(screen.getByText('株式会社クラウド')).toBeInTheDocument();
      });
    });

    it('should display application dates', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/01/15')).toBeInTheDocument();
        expect(screen.getByText('2024/01/10')).toBeInTheDocument();
        expect(screen.getByText('2024/01/08')).toBeInTheDocument();
      });
    });

    it('should display status badges with correct styling', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        // Applied status
        const appliedStatus = screen.getByText('応募済み');
        expect(appliedStatus).toHaveClass('bg-blue-100', 'text-blue-800');

        // Interview scheduled status
        const interviewStatus = screen.getByText('面接予定');
        expect(interviewStatus).toHaveClass('bg-green-100', 'text-green-800');

        // Withdrawn status
        const withdrawnStatus = screen.getByText('辞退');
        expect(withdrawnStatus).toHaveClass('bg-gray-100', 'text-gray-800');
      });
    });
  });

  describe('Status Filtering', () => {
    beforeEach(() => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });
    });

    it('should show all applications by default', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });

    it('should filter applications by applied status', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const appliedFilter = screen.getByText('応募済み').closest('button');
      await user.click(appliedFilter!);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.queryByText('バックエンド開発者')).not.toBeInTheDocument();
        expect(screen.queryByText('DevOpsエンジニア')).not.toBeInTheDocument();
      });
    });

    it('should filter applications by interview scheduled status', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
      });

      const interviewFilter = screen.getByText('面接予定').closest('button');
      await user.click(interviewFilter!);

      await waitFor(() => {
        expect(screen.queryByText('フロントエンド開発者')).not.toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.queryByText('DevOpsエンジニア')).not.toBeInTheDocument();
      });
    });

    it('should return to all applications when all filter is selected', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Filter by applied
      const appliedFilter = screen.getByText('応募済み').closest('button');
      await user.click(appliedFilter!);

      await waitFor(() => {
        expect(screen.queryByText('バックエンド開発者')).not.toBeInTheDocument();
      });

      // Return to all
      const allFilter = screen.getByText('すべて').closest('button');
      await user.click(allFilter!);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();
      });
    });
  });

  describe('Status Updates', () => {
    beforeEach(() => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });
    });

    it('should update application status successfully', async () => {
      mockApiClient.updateApplicationStatus.mockResolvedValue({
        success: true,
        data: { ...mockApplications[0], status: 'withdrawn' },
      });

      // Mock the second call to getApplications after status update
      mockApiClient.getApplications
        .mockResolvedValueOnce({
          success: true,
          data: mockApplications,
        })
        .mockResolvedValueOnce({
          success: true,
          data: mockApplications.map(app =>
            app.id === 1 ? { ...app, status: 'withdrawn' as const } : app
          ),
        });

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Find and click withdrawal button for first application
      const withdrawalButtons = screen.getAllByText('応募辞退');
      await user.click(withdrawalButtons[0]);

      expect(mockApiClient.updateApplicationStatus).toHaveBeenCalledWith(1, 'withdrawn');

      await waitFor(() => {
        expect(mockApiClient.getApplications).toHaveBeenCalledTimes(2);
      });
    });

    it('should handle status update API failure', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.updateApplicationStatus.mockRejectedValue(new Error('API Error'));

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const withdrawalButtons = screen.getAllByText('応募辞退');
      await user.click(withdrawalButtons[0]);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to update application status:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle unsuccessful status update response', async () => {
      mockApiClient.updateApplicationStatus.mockResolvedValue({
        success: false,
        error: {
          type: 'update_error',
          title: 'エラー',
          detail: 'Status update failed',
          status: 400,
        },
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      const withdrawalButtons = screen.getAllByText('応募辞退');
      await user.click(withdrawalButtons[0]);

      expect(mockApiClient.updateApplicationStatus).toHaveBeenCalledWith(1, 'withdrawn');

      // Should not refresh applications on failure
      expect(mockApiClient.getApplications).toHaveBeenCalledTimes(1);
    });
  });

  describe('Empty States', () => {
    it('should display empty state when no applications exist', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('まだ応募した求人がありません')).toBeInTheDocument();
        expect(screen.getByText('求人を探して応募してみましょう！')).toBeInTheDocument();
      });
    });

    it('should show explore jobs button in empty state', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        const exploreButton = screen.getByText('求人を探す');
        expect(exploreButton).toBeInTheDocument();
      });

      const exploreButton = screen.getByText('求人を探す');
      await user.click(exploreButton);

      expect(mockPush).toHaveBeenCalledWith('/jobs');
    });

    it('should display empty message when filter returns no results', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: [mockApplications[0]], // Only one application with 'applied' status
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });

      // Filter by interview scheduled (should return no results)
      const interviewFilter = screen.getByText('面接予定').closest('button');
      await user.click(interviewFilter!);

      await waitFor(() => {
        expect(screen.getByText('該当する応募がありません')).toBeInTheDocument();
      });
    });
  });

  describe('Error Handling', () => {
    it('should handle API failure when fetching applications', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getApplications.mockRejectedValue(new Error('API Error'));

      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch applications:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle unsuccessful API response when fetching applications', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: false,
        error: {
          type: 'fetch_error',
          title: 'エラー',
          detail: 'Failed to fetch applications',
          status: 500,
        },
      });

      render(<ApplicationsPage />);

      await waitFor(() => {
        // Should show empty state when API returns unsuccessful response
        expect(screen.getByText('まだ応募した求人がありません')).toBeInTheDocument();
      });
    });
  });

  describe('Loading States', () => {
    it('should show loading state while fetching applications', () => {
      mockApiClient.getApplications.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      render(<ApplicationsPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should show applications after loading completes', async () => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });

      render(<ApplicationsPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('読み込み中...')).not.toBeInTheDocument();
        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
      });
    });
  });

  describe('Responsive Design and Accessibility', () => {
    beforeEach(() => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });
    });

    it('should have proper page structure with semantic elements', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByRole('main')).toBeInTheDocument();
        expect(screen.getByRole('heading', { level: 1 })).toBeInTheDocument();
      });
    });

    it('should have accessible filter buttons', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        const filterButtons = screen.getAllByRole('button');
        const statusFilterButtons = filterButtons.filter(button =>
          ['すべて', '応募済み', '面接予定', '内定', '不採用', '辞退'].includes(
            button.textContent || ''
          )
        );

        expect(statusFilterButtons.length).toBeGreaterThan(0);
      });
    });

    it('should have accessible application cards', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        const withdrawalButtons = screen.getAllByText('応募辞退');
        withdrawalButtons.forEach(button => {
          expect(button.closest('button')).toBeInTheDocument();
        });
      });
    });
  });

  describe('Data Display Formatting', () => {
    beforeEach(() => {
      mockApiClient.getApplications.mockResolvedValue({
        success: true,
        data: mockApplications,
      });
    });

    it('should format dates correctly', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/01/15')).toBeInTheDocument();
        expect(screen.getByText('2024/01/10')).toBeInTheDocument();
        expect(screen.getByText('2024/01/08')).toBeInTheDocument();
      });
    });

    it('should display employment types correctly', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('正社員')).toBeInTheDocument();
        expect(screen.getByText('契約社員')).toBeInTheDocument();
      });
    });

    it('should display salary ranges correctly', async () => {
      render(<ApplicationsPage />);

      await waitFor(() => {
        expect(screen.getByText('40万円 - 60万円')).toBeInTheDocument();
        expect(screen.getByText('50万円 - 80万円')).toBeInTheDocument();
        expect(screen.getByText('60万円 - 90万円')).toBeInTheDocument();
      });
    });
  });
});