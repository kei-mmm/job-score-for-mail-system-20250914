/**
 * ApplicationCard コンポーネントテスト - 応募カード機能の包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import ApplicationCard from '../ApplicationCard';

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

const mockApplication = {
  id: 1,
  job_id: 123,
  status: 'pending',
  applied_at: '2024-01-15T10:30:00Z',
  job: {
    id: 123,
    title: 'フロントエンドエンジニア',
    company_name: '株式会社テスト',
    prefecture_name: '東京都',
    city_name: '渋谷区',
    employment_type_name: 'アルバイト',
    hourly_wage_min: 1500,
    hourly_wage_max: 2000,
  },
};

const mockOnStatusUpdate = jest.fn();

describe('ApplicationCard', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    it('should render application card with job information', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('フロントエンドエンジニア')).toBeInTheDocument();
      expect(screen.getByText('株式会社テスト')).toBeInTheDocument();
      expect(screen.getByText('東京都 渋谷区')).toBeInTheDocument();
      expect(screen.getByText('アルバイト')).toBeInTheDocument();
      expect(screen.getByText('¥1,500〜¥2,000')).toBeInTheDocument();
    });

    it('should render application date correctly', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText(/応募日: 2024年1月15日/)).toBeInTheDocument();
    });

    it('should render job detail link with correct href', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const detailLink = screen.getByText('求人詳細').closest('a');
      expect(detailLink).toHaveAttribute('href', '/jobs/123');
    });

    it('should render job title as clickable link', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const titleLink = screen.getByText('フロントエンドエンジニア').closest('a');
      expect(titleLink).toHaveAttribute('href', '/jobs/123');
    });
  });

  describe('Status Display', () => {
    it('should display pending status correctly', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'pending' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const statusBadge = screen.getByText('応募中');
      expect(statusBadge).toBeInTheDocument();
      expect(statusBadge).toHaveClass('bg-yellow-100', 'text-yellow-800');
    });

    it('should display reviewing status correctly', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'reviewing' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const statusBadge = screen.getByText('書類選考中');
      expect(statusBadge).toBeInTheDocument();
      expect(statusBadge).toHaveClass('bg-blue-100', 'text-blue-800');
    });

    it('should display interview status correctly', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'interview' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const statusBadge = screen.getByText('面接待ち');
      expect(statusBadge).toBeInTheDocument();
      expect(statusBadge).toHaveClass('bg-purple-100', 'text-purple-800');
    });

    it('should display accepted status correctly', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'accepted' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const statusBadge = screen.getByText('採用');
      expect(statusBadge).toBeInTheDocument();
      expect(statusBadge).toHaveClass('bg-green-100', 'text-green-800');
    });

    it('should display rejected status correctly', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'rejected' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const statusBadge = screen.getByText('不採用');
      expect(statusBadge).toBeInTheDocument();
      expect(statusBadge).toHaveClass('bg-red-100', 'text-red-800');
    });
  });

  describe('Status-Specific Content', () => {
    it('should show interview notice for interview status', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'interview' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('面接予定')).toBeInTheDocument();
      expect(
        screen.getByText(
          '企業からの連絡をお待ちください。面接の詳細が決まりましたら、登録いただいたメールアドレスにご連絡いたします。'
        )
      ).toBeInTheDocument();
    });

    it('should show acceptance message for accepted status', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'accepted' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('おめでとうございます！')).toBeInTheDocument();
      expect(
        screen.getByText(
          '採用が決定いたしました。今後の手続きについては企業から直接ご連絡いたします。'
        )
      ).toBeInTheDocument();
    });

    it('should show rejection message for rejected status', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'rejected' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('選考結果')).toBeInTheDocument();
      expect(
        screen.getByText(
          '今回は残念ながらご縁がございませんでした。他の求人もぜひご検討ください。'
        )
      ).toBeInTheDocument();
    });
  });

  describe('Action Buttons', () => {
    it('should show withdrawal button for pending status', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'pending' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('応募辞退')).toBeInTheDocument();
    });

    it('should not show withdrawal button for non-pending status', () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'accepted' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.queryByText('応募辞退')).not.toBeInTheDocument();
    });

    it('should call onStatusUpdate when withdrawal button is clicked', async () => {
      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'pending' }}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      const withdrawalButton = screen.getByText('応募辞退');
      await user.click(withdrawalButton);

      expect(mockOnStatusUpdate).toHaveBeenCalledWith(1, 'withdrawn');
    });
  });

  describe('Wage Formatting', () => {
    it('should format wage range correctly', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('¥1,500〜¥2,000')).toBeInTheDocument();
    });

    it('should handle single wage value', () => {
      const singleWageApplication = {
        ...mockApplication,
        job: {
          ...mockApplication.job,
          hourly_wage_min: 1500,
          hourly_wage_max: 1500,
        },
      };

      render(
        <ApplicationCard
          application={singleWageApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('¥1,500〜')).toBeInTheDocument();
    });

    it('should handle missing wage information', () => {
      const noWageApplication = {
        ...mockApplication,
        job: {
          ...mockApplication.job,
          hourly_wage_min: undefined,
          hourly_wage_max: undefined,
        },
      };

      render(
        <ApplicationCard
          application={noWageApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText('時給応相談')).toBeInTheDocument();
    });
  });

  describe('Loading States', () => {
    it('should show loading state when updating status', async () => {
      const delayedUpdate = jest.fn(
        () =>
          new Promise((resolve) => setTimeout(() => resolve(undefined), 100))
      );

      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'pending' }}
          onStatusUpdate={delayedUpdate}
        />
      );

      const withdrawalButton = screen.getByText('応募辞退');
      await user.click(withdrawalButton);

      expect(screen.getByText('処理中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('処理中...')).not.toBeInTheDocument();
      });
    });

    it('should prevent multiple clicks during loading', async () => {
      let resolveUpdate: () => void;
      const delayedUpdate = jest.fn(
        () =>
          new Promise<void>((resolve) => {
            resolveUpdate = resolve;
          })
      );

      render(
        <ApplicationCard
          application={{ ...mockApplication, status: 'pending' }}
          onStatusUpdate={delayedUpdate}
        />
      );

      const withdrawalButton = screen.getByText('応募辞退');

      // First click
      await user.click(withdrawalButton);
      expect(delayedUpdate).toHaveBeenCalledTimes(1);

      // Second click while loading
      await user.click(withdrawalButton);
      expect(delayedUpdate).toHaveBeenCalledTimes(1); // Should not be called again

      // Resolve the promise
      resolveUpdate!();
      await waitFor(() => {
        expect(screen.queryByText('処理中...')).not.toBeInTheDocument();
      });
    });
  });

  describe('Date Formatting', () => {
    it('should format Japanese date correctly', () => {
      const testApplication = {
        ...mockApplication,
        applied_at: '2023-12-25T15:45:30Z',
      };

      render(
        <ApplicationCard
          application={testApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      expect(screen.getByText(/応募日: 2023年12月25日/)).toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('should handle unknown status gracefully', () => {
      const unknownStatusApplication = {
        ...mockApplication,
        status: 'unknown_status',
      };

      render(
        <ApplicationCard
          application={unknownStatusApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      // Should fall back to the status value
      expect(screen.getByText('unknown_status')).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have proper semantic structure', () => {
      render(
        <ApplicationCard
          application={mockApplication}
          onStatusUpdate={mockOnStatusUpdate}
        />
      );

      // Check for links
      const titleLink = screen.getByRole('link', { name: /フロントエンドエンジニア/ });
      const detailLink = screen.getByRole('link', { name: /求人詳細/ });

      expect(titleLink).toBeInTheDocument();
      expect(detailLink).toBeInTheDocument();

      // Check for button
      const withdrawButton = screen.queryByRole('button', { name: /応募辞退/ });
      if (mockApplication.status === 'pending') {
        expect(withdrawButton).toBeInTheDocument();
      }
    });
  });
});