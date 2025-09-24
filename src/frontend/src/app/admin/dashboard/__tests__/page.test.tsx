/**
 * Admin Dashboard Page テスト - 管理者ダッシュボードページの包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter } from 'next/navigation';
import AdminDashboardPage from '../page';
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
    getAdminStats: jest.fn(),
    getRecentApplications: jest.fn(),
    getSystemHealth: jest.fn(),
  },
}));

const mockUseRouter = useRouter as jest.MockedFunction<typeof useRouter>;
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

const mockPush = jest.fn();

const mockAdminStats = {
  total_jobs: 150,
  active_jobs: 120,
  total_applications: 450,
  pending_applications: 75,
  total_users: 300,
  new_users_this_month: 25,
  application_rate: 65.5,
};

const mockRecentApplications = [
  {
    id: 1,
    job_id: 101,
    user_id: 1,
    status: 'applied' as const,
    applied_at: '2024-01-20T10:00:00Z',
    user: {
      id: 1,
      email: 'user1@example.com',
      name: '田中太郎',
    },
    job: {
      id: 101,
      title: 'フロントエンド開発者',
      company: '株式会社テクノロジー',
    },
  },
  {
    id: 2,
    job_id: 102,
    user_id: 2,
    status: 'interview_scheduled' as const,
    applied_at: '2024-01-19T14:30:00Z',
    user: {
      id: 2,
      email: 'user2@example.com',
      name: '佐藤花子',
    },
    job: {
      id: 102,
      title: 'バックエンド開発者',
      company: '株式会社システム',
    },
  },
  {
    id: 3,
    job_id: 103,
    user_id: 3,
    status: 'offered' as const,
    applied_at: '2024-01-18T09:15:00Z',
    user: {
      id: 3,
      email: 'user3@example.com',
      name: '鈴木一郎',
    },
    job: {
      id: 103,
      title: 'DevOpsエンジニア',
      company: '株式会社クラウド',
    },
  },
];

const mockSystemHealth = {
  database: { status: 'healthy', response_time: 25 },
  api: { status: 'healthy', response_time: 150 },
  cache: { status: 'healthy', response_time: 5 },
  email: { status: 'degraded', response_time: 1200 },
};

describe('Admin Dashboard Page', () => {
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

      render(<AdminDashboardPage />);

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

      render(<AdminDashboardPage />);

      expect(mockPush).toHaveBeenCalledWith('/');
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

      render(<AdminDashboardPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should fetch dashboard data on mount when authenticated as admin', async () => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });

      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(mockApiClient.getAdminStats).toHaveBeenCalled();
        expect(mockApiClient.getRecentApplications).toHaveBeenCalled();
        expect(mockApiClient.getSystemHealth).toHaveBeenCalled();
      });
    });
  });

  describe('Statistics Display', () => {
    beforeEach(() => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });
    });

    it('should render dashboard title', async () => {
      render(<AdminDashboardPage />);

      expect(screen.getByText('ダッシュボード')).toBeInTheDocument();
    });

    it('should display job statistics', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('総求人数')).toBeInTheDocument();
        expect(screen.getByText('150')).toBeInTheDocument();
        expect(screen.getByText('公開中')).toBeInTheDocument();
        expect(screen.getByText('120')).toBeInTheDocument();
      });
    });

    it('should display application statistics', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('総応募数')).toBeInTheDocument();
        expect(screen.getByText('450')).toBeInTheDocument();
        expect(screen.getByText('審査中')).toBeInTheDocument();
        expect(screen.getByText('75')).toBeInTheDocument();
      });
    });

    it('should display user statistics', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('総ユーザー数')).toBeInTheDocument();
        expect(screen.getByText('300')).toBeInTheDocument();
        expect(screen.getByText('今月の新規ユーザー')).toBeInTheDocument();
        expect(screen.getByText('25')).toBeInTheDocument();
      });
    });

    it('should display application rate', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('応募率')).toBeInTheDocument();
        expect(screen.getByText('65.5%')).toBeInTheDocument();
      });
    });

    it('should apply correct styling to stat cards', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        const statCards = screen.getAllByText(/総求人数|総応募数|総ユーザー数|応募率/);
        statCards.forEach(card => {
          const cardElement = card.closest('.bg-white');
          expect(cardElement).toHaveClass('bg-white', 'rounded-lg', 'shadow');
        });
      });
    });
  });

  describe('Recent Applications Display', () => {
    beforeEach(() => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });
    });

    it('should display recent applications section', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('最近の応募')).toBeInTheDocument();
      });
    });

    it('should display application details', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('田中太郎')).toBeInTheDocument();
        expect(screen.getByText('佐藤花子')).toBeInTheDocument();
        expect(screen.getByText('鈴木一郎')).toBeInTheDocument();

        expect(screen.getByText('フロントエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('バックエンド開発者')).toBeInTheDocument();
        expect(screen.getByText('DevOpsエンジニア')).toBeInTheDocument();

        expect(screen.getByText('株式会社テクノロジー')).toBeInTheDocument();
        expect(screen.getByText('株式会社システム')).toBeInTheDocument();
        expect(screen.getByText('株式会社クラウド')).toBeInTheDocument();
      });
    });

    it('should display application statuses with correct styling', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        const appliedStatus = screen.getByText('応募済み');
        expect(appliedStatus).toHaveClass('bg-blue-100', 'text-blue-800');

        const interviewStatus = screen.getByText('面接予定');
        expect(interviewStatus).toHaveClass('bg-green-100', 'text-green-800');

        const offeredStatus = screen.getByText('内定');
        expect(offeredStatus).toHaveClass('bg-purple-100', 'text-purple-800');
      });
    });

    it('should display application dates', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('2024/01/20')).toBeInTheDocument();
        expect(screen.getByText('2024/01/19')).toBeInTheDocument();
        expect(screen.getByText('2024/01/18')).toBeInTheDocument();
      });
    });

    it('should provide link to view all applications', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        const viewAllLink = screen.getByText('すべての応募を見る');
        expect(viewAllLink.closest('a')).toHaveAttribute('href', '/admin/applications');
      });
    });
  });

  describe('System Health Display', () => {
    beforeEach(() => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });
    });

    it('should display system health section', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('システム状態')).toBeInTheDocument();
      });
    });

    it('should display service statuses', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('データベース')).toBeInTheDocument();
        expect(screen.getByText('API')).toBeInTheDocument();
        expect(screen.getByText('キャッシュ')).toBeInTheDocument();
        expect(screen.getByText('メール')).toBeInTheDocument();
      });
    });

    it('should display response times', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('25ms')).toBeInTheDocument();
        expect(screen.getByText('150ms')).toBeInTheDocument();
        expect(screen.getByText('5ms')).toBeInTheDocument();
        expect(screen.getByText('1200ms')).toBeInTheDocument();
      });
    });

    it('should apply correct status styling', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        // Healthy services should have green indicators
        const healthyIndicators = screen.getAllByText('正常').map(text =>
          text.closest('.bg-green-100')
        );
        expect(healthyIndicators.length).toBe(3);

        // Degraded service should have yellow indicator
        const degradedIndicator = screen.getByText('低下').closest('.bg-yellow-100');
        expect(degradedIndicator).toBeInTheDocument();
      });
    });
  });

  describe('Quick Actions', () => {
    beforeEach(() => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });
    });

    it('should display quick action buttons', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('求人管理')).toBeInTheDocument();
        expect(screen.getByText('ユーザー管理')).toBeInTheDocument();
        expect(screen.getByText('分析')).toBeInTheDocument();
      });
    });

    it('should navigate to correct pages when quick action buttons are clicked', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByText('求人管理')).toBeInTheDocument();
      });

      const jobManagementButton = screen.getByText('求人管理').closest('a');
      const userManagementButton = screen.getByText('ユーザー管理').closest('a');
      const analyticsButton = screen.getByText('分析').closest('a');

      expect(jobManagementButton).toHaveAttribute('href', '/admin/jobs');
      expect(userManagementButton).toHaveAttribute('href', '/admin/users');
      expect(analyticsButton).toHaveAttribute('href', '/admin/analytics');
    });
  });

  describe('Error Handling', () => {
    it('should handle stats API failure gracefully', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getAdminStats.mockRejectedValue(new Error('Stats API Error'));
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });

      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch admin stats:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle recent applications API failure gracefully', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockRejectedValue(new Error('Applications API Error'));
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });

      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch recent applications:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle system health API failure gracefully', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockRejectedValue(new Error('Health API Error'));

      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith(
          'Failed to fetch system health:',
          expect.any(Error)
        );
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Loading States', () => {
    it('should show loading state while fetching data', () => {
      mockApiClient.getAdminStats.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );
      mockApiClient.getRecentApplications.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );
      mockApiClient.getSystemHealth.mockImplementation(
        () => new Promise(() => {}) // Never resolves
      );

      render(<AdminDashboardPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();
    });

    it('should show dashboard content after loading completes', async () => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });

      render(<AdminDashboardPage />);

      expect(screen.getByText('読み込み中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('読み込み中...')).not.toBeInTheDocument();
        expect(screen.getByText('総求人数')).toBeInTheDocument();
        expect(screen.getByText('最近の応募')).toBeInTheDocument();
        expect(screen.getByText('システム状態')).toBeInTheDocument();
      });
    });
  });

  describe('Responsive Design and Accessibility', () => {
    beforeEach(() => {
      mockApiClient.getAdminStats.mockResolvedValue({
        success: true,
        data: mockAdminStats,
      });
      mockApiClient.getRecentApplications.mockResolvedValue({
        success: true,
        data: mockRecentApplications,
      });
      mockApiClient.getSystemHealth.mockResolvedValue({
        success: true,
        data: mockSystemHealth,
      });
    });

    it('should have proper page structure with semantic elements', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        expect(screen.getByRole('main')).toBeInTheDocument();
        expect(screen.getByRole('heading', { level: 1 })).toBeInTheDocument();
      });
    });

    it('should have responsive grid layout for stats', async () => {
      const { container } = render(<AdminDashboardPage />);

      await waitFor(() => {
        const statsGrid = container.querySelector('.grid');
        expect(statsGrid).toHaveClass('grid-cols-1', 'md:grid-cols-2', 'lg:grid-cols-4');
      });
    });

    it('should have accessible navigation links', async () => {
      render(<AdminDashboardPage />);

      await waitFor(() => {
        const quickActionLinks = screen.getAllByRole('link');
        const adminLinks = quickActionLinks.filter(link =>
          link.getAttribute('href')?.startsWith('/admin/')
        );

        expect(adminLinks.length).toBeGreaterThan(0);
      });
    });
  });
});