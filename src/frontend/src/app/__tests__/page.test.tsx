import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import HomePage from '../page';

// Mock Next.js components
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    replace: jest.fn(),
    back: jest.fn(),
  }),
  useSearchParams: () => ({
    get: jest.fn(),
  }),
}));

jest.mock('next/link', () => {
  return ({ children, href, ...props }: any) => {
    return (
      <a href={href} {...props}>
        {children}
      </a>
    );
  };
});

// Mock API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    searchJobs: jest.fn().mockResolvedValue({
      success: true,
      data: {
        jobs: [
          {
            id: 1,
            title: 'Test Job',
            company_name: 'Test Company',
            prefecture_name: 'Tokyo',
            city_name: 'Shibuya',
            employment_type_name: 'Part-time',
            score: 8.5,
          }
        ],
        total: 1,
        page: 1,
        per_page: 6,
        total_pages: 1,
      }
    }),
    getRecommendedJobs: jest.fn().mockResolvedValue({
      success: false,
      data: null
    }),
    trackUserAction: jest.fn(),
  }
}));

describe('HomePage', () => {
  beforeEach(async () => {
    render(<HomePage />);
    // Wait for async operations to complete
    await waitFor(() => {
      expect(screen.getByText('あなたにぴったりの')).toBeInTheDocument();
    });
  });

  describe('Header Section', () => {
    it('renders the main header with logo and navigation', () => {
      // Use getAllByText and check the first occurrence (header)
      const jobMatchingTexts = screen.getAllByText('Job Matching System');
      expect(jobMatchingTexts).toHaveLength(2); // Header and footer

      // Use getAllByText to handle multiple occurrences
      const jobSearchLinks = screen.getAllByText('求人検索');
      expect(jobSearchLinks.length).toBeGreaterThanOrEqual(1);

      expect(screen.getByText('プロフィール')).toBeInTheDocument();
      expect(screen.getByText('ログイン')).toBeInTheDocument();
    });

    it('has correct navigation links', () => {
      // Use getAllByText and check the first occurrence (in header nav)
      const jobsLinks = screen.getAllByText('求人検索');
      const jobsLink = jobsLinks[0].closest('a');

      const profileLink = screen.getByText('プロフィール').closest('a');
      const loginLink = screen.getByText('ログイン').closest('a');

      expect(jobsLink).toHaveAttribute('href', '/jobs');
      expect(profileLink).toHaveAttribute('href', '/profile');
      expect(loginLink).toHaveAttribute('href', '/login');
    });
  });

  describe('Hero Section', () => {
    it('displays the main heading and description', () => {
      const h1 = screen.getByRole('heading', { level: 1 });
      expect(h1).toHaveTextContent('あなたにぴったりの');
      expect(h1).toHaveTextContent('バイトを見つけよう');

      expect(
        screen.getByText(/AIが分析するパーソナライズされた求人マッチングで/)
      ).toBeInTheDocument();
    });

    it('has call-to-action buttons with correct links', () => {
      const searchButton = screen.getByText('求人を探す').closest('a');
      const registerButton = screen.getByText('無料登録').closest('a');

      expect(searchButton).toHaveAttribute('href', '/jobs');
      expect(registerButton).toHaveAttribute('href', '/register');
    });

    it('displays heroicons in CTA buttons', () => {
      // Check for icon presence by checking if the buttons contain SVG elements
      const searchButton = screen.getByText('求人を探す').closest('a');
      const registerButton = screen.getByText('無料登録').closest('a');

      expect(searchButton?.querySelector('svg')).toBeInTheDocument();
      expect(registerButton?.querySelector('svg')).toBeInTheDocument();
    });
  });

  describe('Features Section', () => {
    it('displays all three feature cards', () => {
      expect(screen.getByText('AIパーソナライズ')).toBeInTheDocument();
      expect(screen.getByText('豊富な求人数')).toBeInTheDocument();
      expect(screen.getByText('簡単応募')).toBeInTheDocument();
    });

    it('displays feature descriptions', () => {
      expect(
        screen.getByText('あなたの応募履歴と傾向を分析し、最適な求人を自動的に見つけ出します')
      ).toBeInTheDocument();
      expect(
        screen.getByText('全国の優良企業から厳選された求人情報を毎日更新しています')
      ).toBeInTheDocument();
      expect(
        screen.getByText('ワンクリックで応募可能。面倒な手続きは一切不要です')
      ).toBeInTheDocument();
    });

    it('has section heading and subtitle', () => {
      expect(screen.getByText('なぜJob Matching Systemが選ばれるのか')).toBeInTheDocument();
      expect(
        screen.getByText('最新のAI技術と豊富なデータ分析により、あなたの希望と経験に最適な求人をお届けします')
      ).toBeInTheDocument();
    });
  });

  describe('Popular Jobs Section', () => {
    it('displays popular jobs heading', () => {
      expect(screen.getByText('人気の求人')).toBeInTheDocument();
      expect(screen.getByText('今週注目の求人をチェック')).toBeInTheDocument();
    });

    it('renders job preview cards', () => {
      const jobCards = screen.getAllByText('コンビニスタッフ募集');
      expect(jobCards).toHaveLength(3);

      const companyNames = screen.getAllByText('セブンイレブン 渋谷店');
      expect(companyNames).toHaveLength(3);
    });

    it('displays job information correctly', () => {
      expect(screen.getAllByText('1,200円〜')).toHaveLength(3);
      expect(screen.getAllByText('東京都渋谷区')).toHaveLength(3);
      expect(screen.getAllByText('シフト制')).toHaveLength(3);
    });

    it('shows job tags', () => {
      expect(screen.getAllByText('未経験OK')).toHaveLength(3);
      expect(screen.getAllByText('駅近')).toHaveLength(3);
      expect(screen.getAllByText('急募')).toHaveLength(3);
      expect(screen.getAllByText('NEW')).toHaveLength(3);
    });

    it('has detail and more buttons with correct links', () => {
      const detailButtons = screen.getAllByText('詳細を見る');
      expect(detailButtons).toHaveLength(3);

      detailButtons.forEach((button, index) => {
        const link = button.closest('a');
        expect(link).toHaveAttribute('href', `/jobs/${index + 1}`);
      });

      const moreButton = screen.getByText('もっと見る').closest('a');
      expect(moreButton).toHaveAttribute('href', '/jobs');
    });
  });

  describe('Footer Section', () => {
    it('displays footer logo and description', () => {
      const footerLogos = screen.getAllByText('Job Matching System');
      expect(footerLogos.length).toBeGreaterThanOrEqual(2); // Header + Footer

      expect(
        screen.getByText('AIによるパーソナライズされた求人マッチングサービス')
      ).toBeInTheDocument();
    });

    it('displays service links', () => {
      expect(screen.getByText('サービス')).toBeInTheDocument();

      const jobsLink = screen.getAllByText('求人検索').find(link =>
        link.closest('a')?.getAttribute('href') === '/jobs'
      );
      expect(jobsLink).toBeInTheDocument();

      expect(screen.getByText('企業一覧')).toBeInTheDocument();
      expect(screen.getByText('エリア別求人')).toBeInTheDocument();
    });

    it('displays support links', () => {
      expect(screen.getByText('サポート')).toBeInTheDocument();
      expect(screen.getByText('ヘルプ')).toBeInTheDocument();
      expect(screen.getByText('お問い合わせ')).toBeInTheDocument();
      expect(screen.getByText('よくある質問')).toBeInTheDocument();
    });

    it('displays company info links', () => {
      expect(screen.getByText('企業情報')).toBeInTheDocument();
      expect(screen.getByText('会社概要')).toBeInTheDocument();
      expect(screen.getByText('プライバシーポリシー')).toBeInTheDocument();
      expect(screen.getByText('利用規約')).toBeInTheDocument();
    });

    it('displays copyright notice', () => {
      expect(screen.getByText('© 2024 Job Matching System. All rights reserved.')).toBeInTheDocument();
    });
  });

  describe('Responsive Design Classes', () => {
    it('applies responsive grid classes to popular jobs', () => {
      const jobGrid = screen.getByText('人気の求人').closest('section')?.querySelector('.grid');
      expect(jobGrid).toHaveClass('md:grid-cols-2', 'lg:grid-cols-3');
    });

    it('applies responsive navigation classes', () => {
      const nav = screen.getByRole('navigation');
      expect(nav).toHaveClass('hidden', 'md:flex');
    });

    it('applies responsive text size classes to hero', () => {
      const heroHeading = screen.getByRole('heading', { level: 1 });
      expect(heroHeading).toHaveClass('text-4xl', 'md:text-6xl');
    });
  });

  describe('Accessibility', () => {
    it('has proper semantic structure', () => {
      expect(screen.getByRole('banner')).toBeInTheDocument(); // header
      expect(screen.getByRole('contentinfo')).toBeInTheDocument(); // footer
      const links = screen.getAllByRole('link');
      expect(links.length).toBeGreaterThan(10);
    });

    it('has proper heading hierarchy', () => {
      const h1 = screen.getByRole('heading', { level: 1 });
      const h2s = screen.getAllByRole('heading', { level: 2 });
      const h3s = screen.getAllByRole('heading', { level: 3 });
      const h4s = screen.getAllByRole('heading', { level: 4 });

      expect(h1).toBeInTheDocument();
      expect(h2s.length).toBeGreaterThanOrEqual(2);
      expect(h3s.length).toBeGreaterThanOrEqual(3);
      // Also include h4s as they exist in the footer
      expect(h4s.length).toBeGreaterThanOrEqual(3);
    });

    it('has navigation landmark', () => {
      expect(screen.getByRole('navigation')).toBeInTheDocument();
    });
  });

  describe('Visual Elements', () => {
    it('applies gradient background to hero section', () => {
      const heroSection = screen.getByRole('heading', { level: 1 }).closest('section');
      expect(heroSection).toHaveClass('bg-gradient-to-r', 'from-primary-600', 'to-primary-700');
    });

    it('applies card styling to feature elements', () => {
      const featureCards = screen.getByText('AIパーソナライズ').closest('.card');
      expect(featureCards).toHaveClass('card');
    });

    it('applies proper color classes', () => {
      const primaryButton = screen.getByText('ログイン').closest('a');
      expect(primaryButton).toHaveClass('btn-primary');
    });
  });

  // Additional coverage tests for uncovered lines
  describe('Error Handling', () => {
    it('handles empty recommended jobs response', async () => {
      // Line 60-61: console.log when no recommended jobs
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      mockApiClient.getRecommendedJobs.mockResolvedValueOnce({
        success: true,
        data: null, // No data
      });

      render(<HomePage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('No recommended jobs available');
      });

      consoleSpy.mockRestore();
    });

    it('logs errors to console when API fails', async () => {
      // Line 62-63: console.error when API fails
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
      const apiError = new Error('Network failed');
      mockApiClient.getRecommendedJobs.mockRejectedValueOnce(apiError);

      render(<HomePage />);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Failed to load featured jobs:', apiError);
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Quick Search Functionality', () => {
    it('handles search with keywords', async () => {
      render(<HomePage />);

      const searchInput = screen.getByPlaceholderText('どんな仕事をお探しですか？');
      const searchButton = screen.getByText('検索');

      await user.type(searchInput, 'エンジニア');
      await user.click(searchButton);

      // Lines 70-72: handleQuickSearch with keyword
      expect(mockPush).toHaveBeenCalledWith('/jobs?keyword=エンジニア');
    });

    it('handles search without keywords', async () => {
      render(<HomePage />);

      const searchButton = screen.getByText('検索');
      await user.click(searchButton);

      // Lines 73-74: handleQuickSearch without keyword
      expect(mockPush).toHaveBeenCalledWith('/jobs');
    });

    it('trims whitespace from search keywords', async () => {
      render(<HomePage />);

      const searchInput = screen.getByPlaceholderText('どんな仕事をお探しですか？');
      const searchButton = screen.getByText('検索');

      await user.type(searchInput, '  エンジニア  ');
      await user.click(searchButton);

      // Should trim whitespace and encode properly
      expect(mockPush).toHaveBeenCalledWith('/jobs?keyword=エンジニア');
    });

    it('handles search form submission via Enter key', async () => {
      render(<HomePage />);

      const searchInput = screen.getByPlaceholderText('どんな仕事をお探しですか？');

      await user.type(searchInput, 'デザイナー{enter}');

      // Should trigger search on Enter key
      expect(mockPush).toHaveBeenCalledWith('/jobs?keyword=デザイナー');
    });

    it('encodes special characters in search keywords correctly', async () => {
      render(<HomePage />);

      const searchInput = screen.getByPlaceholderText('どんな仕事をお探しですか？');
      const searchButton = screen.getByText('検索');

      await user.type(searchInput, 'C++ プログラマー');
      await user.click(searchButton);

      // Should properly encode special characters
      expect(mockPush).toHaveBeenCalledWith('/jobs?keyword=C%2B%2B%20プログラマー');
    });
  });

  describe('Job Click Tracking', () => {
    it('handles job click when trackUserAction fails gracefully', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      // Mock tracking failure
      mockApiClient.trackUserAction.mockRejectedValueOnce(new Error('Tracking failed'));

      // Mock successful job data
      mockApiClient.getRecommendedJobs.mockResolvedValueOnce({
        success: true,
        data: [mockJob],
      });

      render(<HomePage />);

      await waitFor(() => {
        expect(screen.getByTestId('job-card-1')).toBeInTheDocument();
      });

      const jobCard = screen.getByTestId('job-card-1');
      await user.click(jobCard);

      // Should still navigate even if tracking fails
      expect(mockPush).toHaveBeenCalledWith('/jobs/1');

      consoleSpy.mockRestore();
    });
  });
});