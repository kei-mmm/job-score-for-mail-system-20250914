/**
 * AdminLayout コンポーネントテスト - 管理者レイアウト機能の包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { useRouter, usePathname } from 'next/navigation';
import AdminLayout from '../AdminLayout';
import { useAuth } from '@/hooks/useAuth';

// Mock Next.js hooks
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
  usePathname: jest.fn(),
}));

// Mock Next.js Link
jest.mock('next/link', () => {
  return function MockLink({ children, href, ...props }: any) {
    return (
      <a href={href} {...props}>
        {children}
      </a>
    );
  };
});

// Mock useAuth hook
jest.mock('@/hooks/useAuth', () => ({
  useAuth: jest.fn(),
}));

const mockUseRouter = useRouter as jest.MockedFunction<typeof useRouter>;
const mockUsePathname = usePathname as jest.MockedFunction<typeof usePathname>;
const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;

const mockPush = jest.fn();
const mockLogout = jest.fn();

describe('AdminLayout', () => {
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
      user: { id: 1, email: 'admin@example.com' },
      isAuthenticated: true,
      isLoading: false,
      login: jest.fn(),
      register: jest.fn(),
      logout: mockLogout,
      refreshUser: jest.fn(),
    });
  });

  describe('Basic Rendering', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should render admin layout with navigation', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getAllByText('管理画面')).toHaveLength(2); // Mobile and desktop
      expect(screen.getByText('Test Content')).toBeInTheDocument();
    });

    it('should render all navigation items', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getAllByText('ダッシュボード')).toHaveLength(3); // Mobile, desktop nav, and header
      expect(screen.getAllByText('求人管理')).toHaveLength(2); // Mobile and desktop nav
      expect(screen.getAllByText('ユーザー管理')).toHaveLength(2); // Mobile and desktop nav
      expect(screen.getAllByText('分析')).toHaveLength(2); // Mobile and desktop nav
      expect(screen.getAllByText('設定')).toHaveLength(2); // Mobile and desktop nav
    });

    it('should render user email in sidebar', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getByText('admin@example.com')).toBeInTheDocument();
    });

    it('should render logout button', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const logoutButton = screen.getByTitle('ログアウト');
      expect(logoutButton).toBeInTheDocument();
    });
  });

  describe('Navigation Links', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should have correct href attributes for navigation links', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const dashboardLinks = screen.getAllByText('ダッシュボード');
      const jobsLinks = screen.getAllByText('求人管理');
      const usersLinks = screen.getAllByText('ユーザー管理');
      const analyticsLinks = screen.getAllByText('分析');
      const settingsLinks = screen.getAllByText('設定');

      // Check first navigation link (mobile or desktop)
      expect(dashboardLinks[0].closest('a')).toHaveAttribute('href', '/admin/dashboard');
      expect(jobsLinks[0].closest('a')).toHaveAttribute('href', '/admin/jobs');
      expect(usersLinks[0].closest('a')).toHaveAttribute('href', '/admin/users');
      expect(analyticsLinks[0].closest('a')).toHaveAttribute('href', '/admin/analytics');
      expect(settingsLinks[0].closest('a')).toHaveAttribute('href', '/admin/settings');
    });
  });

  describe('Active Page Highlighting', () => {
    it('should highlight dashboard when on dashboard page', () => {
      mockUsePathname.mockReturnValue('/admin/dashboard');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const dashboardLinks = screen.getAllByText('ダッシュボード');
      const dashboardLink = dashboardLinks[0].closest('a'); // First nav link
      expect(dashboardLink).toHaveClass('bg-primary-50', 'text-primary-600');
    });

    it('should highlight jobs when on jobs page', () => {
      mockUsePathname.mockReturnValue('/admin/jobs');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const jobsLinks = screen.getAllByText('求人管理');
      const jobsLink = jobsLinks[0].closest('a'); // First nav link
      expect(jobsLink).toHaveClass('bg-primary-50', 'text-primary-600');
    });

    it('should highlight users when on users page', () => {
      mockUsePathname.mockReturnValue('/admin/users');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const usersLinks = screen.getAllByText('ユーザー管理');
      const usersLink = usersLinks[0].closest('a'); // First nav link
      expect(usersLink).toHaveClass('bg-primary-50', 'text-primary-600');
    });

    it('should not highlight inactive pages', () => {
      mockUsePathname.mockReturnValue('/admin/dashboard');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const jobsLinks = screen.getAllByText('求人管理');
      const jobsLink = jobsLinks[0].closest('a'); // First nav link
      expect(jobsLink).toHaveClass('text-gray-700');
      expect(jobsLink).not.toHaveClass('bg-primary-50', 'text-primary-600');
    });
  });

  describe('Page Title Display', () => {
    it('should display correct page title for dashboard', () => {
      mockUsePathname.mockReturnValue('/admin/dashboard');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Header should show page title
      expect(screen.getAllByText('ダッシュボード')).toHaveLength(3); // Mobile nav, desktop nav, and header
    });

    it('should display correct page title for jobs', () => {
      mockUsePathname.mockReturnValue('/admin/jobs');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const titleElements = screen.getAllByText('求人管理');
      expect(titleElements.length).toBeGreaterThanOrEqual(1);
    });

    it('should display fallback page title for unknown routes', () => {
      mockUsePathname.mockReturnValue('/admin/unknown');

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getByText('ページ')).toBeInTheDocument();
    });
  });

  describe('Mobile Navigation', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should show mobile menu button', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Mobile menu button should be present (but hidden on desktop)
      const buttons = screen.getAllByRole('button');
      const mobileMenuButton = buttons.find(button =>
        button.className.includes('lg:hidden') &&
        button.querySelector('svg')
      );
      expect(mobileMenuButton).toBeInTheDocument();
    });

    it('should toggle mobile sidebar when menu button is clicked', async () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const buttons = screen.getAllByRole('button');
      const mobileMenuButton = buttons.find(button =>
        button.className.includes('lg:hidden') &&
        button.querySelector('svg')
      );

      // Click to open mobile menu
      await user.click(mobileMenuButton!);

      // Mobile sidebar should be visible (check by looking for close button)
      await waitFor(() => {
        const closeButton = buttons.find(button =>
          button.querySelector('svg') &&
          !button.className.includes('lg:hidden')
        );
        expect(closeButton).toBeInTheDocument();
      });
    });

    it('should close mobile sidebar when overlay is clicked', async () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const buttons = screen.getAllByRole('button');
      const mobileMenuButton = buttons.find(button =>
        button.className.includes('lg:hidden') &&
        button.querySelector('svg')
      );

      // Open mobile menu first
      await user.click(mobileMenuButton!);

      // Find and click the overlay
      await waitFor(async () => {
        const overlay = document.querySelector('.fixed.inset-0.bg-gray-900\\/80');
        expect(overlay).toBeInTheDocument();

        // Click the overlay to close
        await user.click(overlay as Element);
      });

      // Sidebar should be hidden again
      await waitFor(() => {
        const sidebarContainer = document.querySelector('.relative.z-50.lg\\:hidden');
        expect(sidebarContainer).toHaveClass('hidden');
      });
    });

    it('should close mobile sidebar when close button is clicked', async () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const buttons = screen.getAllByRole('button');
      const mobileMenuButton = buttons.find(button =>
        button.className.includes('lg:hidden') &&
        button.querySelector('svg')
      );

      // Open mobile menu first
      await user.click(mobileMenuButton!);

      // Find and click the close button
      await waitFor(async () => {
        const closeButton = document.querySelector('button[type="button"] svg.h-6.w-6.text-white')?.parentElement;
        expect(closeButton).toBeInTheDocument();

        // Click the close button
        await user.click(closeButton as Element);
      });

      // Sidebar should be hidden again
      await waitFor(() => {
        const sidebarContainer = document.querySelector('.relative.z-50.lg\\:hidden');
        expect(sidebarContainer).toHaveClass('hidden');
      });
    });
  });

  describe('Logout Functionality', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should call logout and redirect when logout button is clicked', async () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const logoutButton = screen.getByTitle('ログアウト');
      await user.click(logoutButton);

      expect(mockLogout).toHaveBeenCalled();
      expect(mockPush).toHaveBeenCalledWith('/');
    });
  });

  describe('User Information Display', () => {
    it('should display user email when provided', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getByText('admin@example.com')).toBeInTheDocument();
    });

    it('should display fallback email when user email is not provided', () => {
      mockUseAuth.mockReturnValue({
        user: { id: 1, email: undefined } as any,
        isAuthenticated: true,
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: mockLogout,
        refreshUser: jest.fn(),
      });

      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      expect(screen.getByText('admin@example.com')).toBeInTheDocument();
    });

    it('should display user avatar placeholder', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Check for avatar placeholder "A"
      expect(screen.getByText('A')).toBeInTheDocument();
    });
  });

  describe('Layout Structure', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should have proper semantic structure', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Should have main element
      const main = screen.getByRole('main');
      expect(main).toBeInTheDocument();
      expect(main).toContainElement(screen.getByText('Test Content'));
    });

    it('should apply proper CSS classes for layout', () => {
      const { container } = render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Check for layout container classes
      expect(container.firstChild).toHaveClass('min-h-screen', 'bg-gray-50');
    });

    it('should have sticky header', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Find the header element by its classes
      const { container } = render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );
      const stickyHeader = container.querySelector('.sticky.top-0');
      expect(stickyHeader).toBeInTheDocument();
    });
  });

  describe('Responsive Design', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should have responsive classes for desktop sidebar', () => {
      const { container } = render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Desktop sidebar should have proper responsive classes
      const desktopSidebar = container.querySelector('.hidden.lg\\:fixed');
      expect(desktopSidebar).toBeInTheDocument();
    });

    it('should have responsive classes for mobile menu button', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const buttons = screen.getAllByRole('button');
      const mobileMenuButton = buttons.find(button =>
        button.className.includes('lg:hidden')
      );
      expect(mobileMenuButton).toHaveClass('lg:hidden');
    });

    it('should have responsive layout classes', () => {
      const { container } = render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Main content area should have responsive padding
      const mainContentContainer = container.querySelector('.lg\\:pl-72');
      expect(mainContentContainer).toHaveClass('lg:pl-72');
    });
  });

  describe('Accessibility', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should have proper navigation landmarks', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const main = screen.getByRole('main');
      expect(main).toBeInTheDocument();
    });

    it('should have accessible logout button', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const logoutButton = screen.getByTitle('ログアウト');
      expect(logoutButton).toHaveAttribute('title', 'ログアウト');
    });

    it('should have keyboard accessible navigation links', async () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const dashboardLinks = screen.getAllByText('ダッシュボード');
      const dashboardLink = dashboardLinks[0]; // First nav link
      dashboardLink.focus();

      // Should be focusable
      expect(dashboardLink).toHaveFocus();
    });
  });

  describe('Icons Display', () => {
    beforeEach(() => {
      mockUsePathname.mockReturnValue('/admin/dashboard');
    });

    it('should display navigation icons', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      // Navigation items should have SVG icons
      const navigationLinks = screen.getAllByRole('link');
      const linksWithIcons = navigationLinks.filter(link =>
        link.querySelector('svg') !== null
      );

      expect(linksWithIcons.length).toBeGreaterThan(0);
    });

    it('should display logout icon', () => {
      render(
        <AdminLayout>
          <div>Test Content</div>
        </AdminLayout>
      );

      const logoutButton = screen.getByTitle('ログアウト');
      const icon = logoutButton.querySelector('svg');
      expect(icon).toBeInTheDocument();
    });
  });
});