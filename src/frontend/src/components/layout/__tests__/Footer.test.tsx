import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import Footer from '../Footer';

// Mock Next.js Link component
jest.mock('next/link', () => {
  return function MockLink({ children, href, ...props }: any) {
    return (
      <a href={href} {...props}>
        {children}
      </a>
    );
  };
});

describe('Footer', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Common Elements', () => {
    it('renders copyright with current year', () => {
      render(<Footer />);

      const currentYear = new Date().getFullYear();
      expect(screen.getByText(new RegExp(currentYear.toString()))).toBeInTheDocument();
      expect(screen.getByText(/Job Matching System. All rights reserved/)).toBeInTheDocument();
    });

    it('renders as footer element', () => {
      render(<Footer />);

      const footer = screen.getByRole('contentinfo');
      expect(footer).toBeInTheDocument();
    });
  });

  describe('Minimal Variant', () => {
    it('renders minimal footer variant', () => {
      render(<Footer variant="minimal" />);

      const currentYear = new Date().getFullYear();
      expect(screen.getByText(`© ${currentYear} Job Matching System. All rights reserved.`)).toBeInTheDocument();
    });

    it('has minimal styling classes', () => {
      render(<Footer variant="minimal" />);

      const footer = screen.getByRole('contentinfo');
      expect(footer).toHaveClass('bg-gray-50', 'border-t', 'border-gray-200');
    });

    it('does not show navigation links in minimal variant', () => {
      render(<Footer variant="minimal" />);

      // Services links should not be present
      expect(screen.queryByText('求人検索')).not.toBeInTheDocument();
      expect(screen.queryByText('サービス')).not.toBeInTheDocument();
      expect(screen.queryByText('サポート')).not.toBeInTheDocument();
    });

    it('centers content in minimal variant', () => {
      render(<Footer variant="minimal" />);

      const content = screen.getByText(/Job Matching System. All rights reserved/).closest('div');
      expect(content).toHaveClass('text-center');
    });
  });

  describe('Default Variant', () => {
    it('renders company logo and name', () => {
      render(<Footer />);

      expect(screen.getByText('Job Matching System')).toBeInTheDocument();
      // Check for icon
      const svgElements = document.querySelectorAll('svg');
      expect(svgElements.length).toBeGreaterThan(0);
    });

    it('displays company description', () => {
      render(<Footer />);

      expect(screen.getByText(/AIによるパーソナライズされた求人マッチングサービス/)).toBeInTheDocument();
    });

    it('shows contact information', () => {
      render(<Footer />);

      expect(screen.getByText('📧 support@jobmatching.com')).toBeInTheDocument();
      expect(screen.getByText('📞 03-1234-5678')).toBeInTheDocument();
      expect(screen.getByText('🕒 平日 9:00-18:00')).toBeInTheDocument();
    });

    it('has proper default styling', () => {
      render(<Footer />);

      const footer = screen.getByRole('contentinfo');
      expect(footer).toHaveClass('bg-gray-900', 'text-white');
    });
  });

  describe('Navigation Links', () => {
    it('renders services section with correct links', () => {
      render(<Footer />);

      expect(screen.getByText('サービス')).toBeInTheDocument();

      const servicesLinks = [
        { text: '求人検索', href: '/jobs' },
        { text: '企業一覧', href: '/companies' },
        { text: 'エリア別求人', href: '/areas' },
        { text: '特集・まとめ', href: '/features' },
        { text: 'おすすめ求人', href: '/recommend' }
      ];

      servicesLinks.forEach(({ text, href }) => {
        const link = screen.getByRole('link', { name: text });
        expect(link).toBeInTheDocument();
        expect(link).toHaveAttribute('href', href);
      });
    });

    it('renders support section with correct links', () => {
      render(<Footer />);

      expect(screen.getByText('サポート')).toBeInTheDocument();

      const supportLinks = [
        { text: 'ヘルプ', href: '/help' },
        { text: '利用ガイド', href: '/guide' },
        { text: 'よくある質問', href: '/faq' },
        { text: 'お問い合わせ', href: '/contact' },
        { text: 'ご意見・ご要望', href: '/feedback' }
      ];

      supportLinks.forEach(({ text, href }) => {
        const link = screen.getByRole('link', { name: text });
        expect(link).toBeInTheDocument();
        expect(link).toHaveAttribute('href', href);
      });
    });

    it('renders company info section with correct links', () => {
      render(<Footer />);

      expect(screen.getByText('企業情報')).toBeInTheDocument();

      const companyLinks = [
        { text: '会社概要', href: '/about' },
        { text: 'お知らせ', href: '/news' },
        { text: '採用情報', href: '/careers' },
        { text: 'プライバシーポリシー', href: '/privacy' },
        { text: '利用規約', href: '/terms' }
      ];

      companyLinks.forEach(({ text, href }) => {
        const link = screen.getByRole('link', { name: text });
        expect(link).toBeInTheDocument();
        expect(link).toHaveAttribute('href', href);
      });
    });

    it('renders additional footer links', () => {
      render(<Footer />);

      const additionalLinks = [
        { text: 'サイトマップ', href: '/sitemap' },
        { text: 'アクセシビリティ', href: '/accessibility' },
        { text: 'セキュリティ', href: '/security' }
      ];

      additionalLinks.forEach(({ text, href }) => {
        const link = screen.getByRole('link', { name: text });
        expect(link).toBeInTheDocument();
        expect(link).toHaveAttribute('href', href);
      });
    });

    it('applies correct hover styles to links', () => {
      render(<Footer />);

      const jobsLink = screen.getByRole('link', { name: '求人検索' });
      expect(jobsLink).toHaveClass('hover:text-white', 'transition-colors');
    });
  });

  describe('Statistics and Info', () => {
    it('displays company statistics', () => {
      render(<Footer />);

      expect(screen.getByText('求人数: 10,000件以上')).toBeInTheDocument();
      expect(screen.getByText('登録企業数: 1,000社以上')).toBeInTheDocument();
    });

    it('shows regulatory compliance information', () => {
      render(<Footer />);

      expect(screen.getByText(/厚生労働省の職業紹介事業許可を取得しています/)).toBeInTheDocument();
      expect(screen.getByText(/求職者と企業をつなぐマッチングプラットフォームです/)).toBeInTheDocument();
    });
  });

  describe('Social Media Links', () => {
    it('renders social media icons with proper accessibility', () => {
      render(<Footer />);

      const twitterLink = screen.getByLabelText('Twitter');
      const facebookLink = screen.getByLabelText('Facebook');
      const lineLink = screen.getByLabelText('LINE');

      expect(twitterLink).toBeInTheDocument();
      expect(facebookLink).toBeInTheDocument();
      expect(lineLink).toBeInTheDocument();

      // All should be links
      expect(twitterLink.tagName).toBe('A');
      expect(facebookLink.tagName).toBe('A');
      expect(lineLink.tagName).toBe('A');
    });

    it('applies correct hover styles to social media links', () => {
      render(<Footer />);

      const twitterLink = screen.getByLabelText('Twitter');
      expect(twitterLink).toHaveClass('text-gray-400', 'hover:text-white', 'transition-colors');
    });

    it('renders SVG icons for social media', () => {
      render(<Footer />);

      // Check that social media icons contain SVG elements
      const twitterLink = screen.getByLabelText('Twitter');
      const facebookLink = screen.getByLabelText('Facebook');
      const lineLink = screen.getByLabelText('LINE');

      expect(twitterLink.querySelector('svg')).toBeInTheDocument();
      expect(facebookLink.querySelector('svg')).toBeInTheDocument();
      expect(lineLink.querySelector('svg')).toBeInTheDocument();
    });
  });

  describe('Layout and Responsiveness', () => {
    it('has proper grid layout for desktop', () => {
      render(<Footer />);

      const gridContainer = document.querySelector('.grid.grid-cols-1.md\\:grid-cols-4');
      expect(gridContainer).toBeInTheDocument();
    });

    it('handles responsive layout classes', () => {
      render(<Footer />);

      const responsiveContainer = document.querySelector('.flex.flex-col.md\\:flex-row');
      expect(responsiveContainer).toBeInTheDocument();
    });

    it('has proper spacing and padding', () => {
      render(<Footer />);

      const footer = screen.getByRole('contentinfo');
      const contentContainer = footer.querySelector('.max-w-7xl');
      expect(contentContainer).toHaveClass('mx-auto', 'px-4', 'sm:px-6', 'lg:px-8');
    });
  });

  describe('Accessibility', () => {
    it('has proper semantic structure', () => {
      render(<Footer />);

      const footer = screen.getByRole('contentinfo');
      expect(footer).toBeInTheDocument();
    });

    it('has proper heading hierarchy', () => {
      render(<Footer />);

      const headings = screen.getAllByRole('heading', { level: 4 });
      expect(headings.length).toBe(3); // Services, Support, Company Info

      expect(screen.getByRole('heading', { name: 'サービス' })).toBeInTheDocument();
      expect(screen.getByRole('heading', { name: 'サポート' })).toBeInTheDocument();
      expect(screen.getByRole('heading', { name: '企業情報' })).toBeInTheDocument();
    });

    it('has accessible social media links', () => {
      render(<Footer />);

      const socialLinks = [
        screen.getByLabelText('Twitter'),
        screen.getByLabelText('Facebook'),
        screen.getByLabelText('LINE')
      ];

      socialLinks.forEach(link => {
        expect(link).toHaveAttribute('aria-label');
      });
    });
  });

  describe('Content Sections', () => {
    it('organizes content into proper sections', () => {
      render(<Footer />);

      // Check that all main sections are present
      expect(screen.getByText('サービス')).toBeInTheDocument();
      expect(screen.getByText('サポート')).toBeInTheDocument();
      expect(screen.getByText('企業情報')).toBeInTheDocument();

      // Check company info section structure
      expect(screen.getByText('Job Matching System')).toBeInTheDocument();
      expect(screen.getByText(/AIによるパーソナライズされた/)).toBeInTheDocument();
    });

    it('has proper visual separation between sections', () => {
      render(<Footer />);

      const borderElement = document.querySelector('.border-t.border-gray-800');
      expect(borderElement).toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('renders without crashing', () => {
      render(<Footer />);
      expect(screen.getByRole('contentinfo')).toBeInTheDocument();
    });

    it('handles undefined variant prop', () => {
      render(<Footer variant={undefined} />);
      expect(screen.getByRole('contentinfo')).toBeInTheDocument();
    });

    it('defaults to default variant when no variant specified', () => {
      render(<Footer />);

      // Should show full footer content
      expect(screen.getByText('サービス')).toBeInTheDocument();
      expect(screen.getByText('サポート')).toBeInTheDocument();
    });

    it('handles missing props gracefully', () => {
      render(<Footer />);
      expect(screen.getByRole('contentinfo')).toBeInTheDocument();
    });
  });

  describe('Date Handling', () => {
    it('shows current year in copyright', () => {
      const currentYear = new Date().getFullYear();
      render(<Footer />);

      expect(screen.getByText(new RegExp(currentYear.toString()))).toBeInTheDocument();
    });

    it('updates year dynamically', () => {
      // Mock date to test year display
      const mockDate = new Date('2025-06-15');
      jest.spyOn(global, 'Date').mockImplementation(() => mockDate as any);

      render(<Footer />);

      expect(screen.getByText(/2025/)).toBeInTheDocument();

      jest.restoreAllMocks();
    });
  });
});