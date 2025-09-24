/**
 * FavoriteCard コンポーネントテスト - お気に入りカード機能の包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import FavoriteCard from '../FavoriteCard';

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

const mockFavorite = {
  id: 1,
  job_id: 123,
  created_at: '2024-01-15T10:30:00Z',
  job: {
    id: 123,
    title: 'フロントエンドエンジニア',
    company_name: '株式会社テスト',
    prefecture_name: '東京都',
    city_name: '渋谷区',
    employment_type_name: 'アルバイト',
    hourly_wage_min: 1500,
    hourly_wage_max: 2000,
    description: 'React/TypeScriptを使用したフロントエンド開発業務です。',
    score: 8.5,
  },
};

const mockOnRemoveFavorite = jest.fn();
const mockOnApplyToJob = jest.fn();

describe('FavoriteCard', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Basic Rendering', () => {
    it('should render favorite card with job information', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('フロントエンドエンジニア')).toBeInTheDocument();
      expect(screen.getByText('株式会社テスト')).toBeInTheDocument();
      expect(screen.getByText('東京都 渋谷区')).toBeInTheDocument();
      expect(screen.getByText('アルバイト')).toBeInTheDocument();
      expect(screen.getByText('¥1,500〜¥2,000')).toBeInTheDocument();
    });

    it('should render job description when provided', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(
        screen.getByText('React/TypeScriptを使用したフロントエンド開発業務です。')
      ).toBeInTheDocument();
    });

    it('should render match score when provided', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('マッチ度: 8.5')).toBeInTheDocument();
    });

    it('should render favorite creation date', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText(/お気に入り追加日: 2024年1月15日/)).toBeInTheDocument();
    });

    it('should render action buttons', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('詳細を見る')).toBeInTheDocument();
      expect(screen.getByText('応募する')).toBeInTheDocument();
    });
  });

  describe('Links and Navigation', () => {
    it('should render job title as clickable link', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const titleLink = screen.getByText('フロントエンドエンジニア').closest('a');
      expect(titleLink).toHaveAttribute('href', '/jobs/123');
    });

    it('should render detail button with correct link', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const detailLink = screen.getByText('詳細を見る').closest('a');
      expect(detailLink).toHaveAttribute('href', '/jobs/123');
    });
  });

  describe('Remove Favorite Functionality', () => {
    it('should call onRemoveFavorite when remove button is clicked', async () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const removeButton = screen.getByTitle('お気に入りから削除');
      await user.click(removeButton);

      expect(mockOnRemoveFavorite).toHaveBeenCalledWith(123);
    });

    it('should show loading state during remove operation', async () => {
      const delayedRemove = jest.fn(
        () =>
          new Promise((resolve) => setTimeout(() => resolve(undefined), 100))
      );

      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={delayedRemove}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const removeButton = screen.getByTitle('お気に入りから削除');
      await user.click(removeButton);

      // Should show loading spinner
      expect(removeButton.querySelector('.animate-spin')).toBeInTheDocument();

      await waitFor(() => {
        expect(removeButton.querySelector('.animate-spin')).not.toBeInTheDocument();
      });
    });

    it('should prevent multiple clicks during remove operation', async () => {
      let resolveRemove: () => void;
      const delayedRemove = jest.fn(
        () =>
          new Promise<void>((resolve) => {
            resolveRemove = resolve;
          })
      );

      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={delayedRemove}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const removeButton = screen.getByTitle('お気に入りから削除');

      // First click
      await user.click(removeButton);
      expect(delayedRemove).toHaveBeenCalledTimes(1);

      // Second click while loading
      await user.click(removeButton);
      expect(delayedRemove).toHaveBeenCalledTimes(1); // Should not be called again

      // Resolve the promise
      resolveRemove!();
      await waitFor(() => {
        expect(removeButton.querySelector('.animate-spin')).not.toBeInTheDocument();
      });
    });
  });

  describe('Apply to Job Functionality', () => {
    it('should call onApplyToJob when apply button is clicked', async () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      expect(mockOnApplyToJob).toHaveBeenCalledWith(123);
    });

    it('should show loading state during apply operation', async () => {
      const delayedApply = jest.fn(
        () =>
          new Promise((resolve) => setTimeout(() => resolve(undefined), 100))
      );

      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={delayedApply}
        />
      );

      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      expect(screen.getByText('応募中...')).toBeInTheDocument();

      await waitFor(() => {
        expect(screen.queryByText('応募中...')).not.toBeInTheDocument();
      });
    });

    it('should prevent multiple clicks during apply operation', async () => {
      let resolveApply: () => void;
      const delayedApply = jest.fn(
        () =>
          new Promise<void>((resolve) => {
            resolveApply = resolve;
          })
      );

      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={delayedApply}
        />
      );

      const applyButton = screen.getByText('応募する');

      // First click
      await user.click(applyButton);
      expect(delayedApply).toHaveBeenCalledTimes(1);

      // Second click while loading
      await user.click(applyButton);
      expect(delayedApply).toHaveBeenCalledTimes(1); // Should not be called again

      // Resolve the promise
      resolveApply!();
      await waitFor(() => {
        expect(screen.queryByText('応募中...')).not.toBeInTheDocument();
      });
    });
  });

  describe('Data Formatting', () => {
    it('should format wage range correctly', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('¥1,500〜¥2,000')).toBeInTheDocument();
    });

    it('should handle single wage value', () => {
      const singleWageFavorite = {
        ...mockFavorite,
        job: {
          ...mockFavorite.job,
          hourly_wage_min: 1500,
          hourly_wage_max: 1500,
        },
      };

      render(
        <FavoriteCard
          favorite={singleWageFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('¥1,500〜')).toBeInTheDocument();
    });

    it('should handle missing wage information', () => {
      const noWageFavorite = {
        ...mockFavorite,
        job: {
          ...mockFavorite.job,
          hourly_wage_min: undefined,
          hourly_wage_max: undefined,
        },
      };

      render(
        <FavoriteCard
          favorite={noWageFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText('時給応相談')).toBeInTheDocument();
    });

    it('should format date correctly', () => {
      const testFavorite = {
        ...mockFavorite,
        created_at: '2023-12-25T15:45:30Z',
      };

      render(
        <FavoriteCard
          favorite={testFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.getByText(/お気に入り追加日: 2023年12月25日/)).toBeInTheDocument();
    });
  });

  describe('Optional Data Handling', () => {
    it('should not render description when not provided', () => {
      const noDescriptionFavorite = {
        ...mockFavorite,
        job: {
          ...mockFavorite.job,
          description: undefined,
        },
      };

      render(
        <FavoriteCard
          favorite={noDescriptionFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(
        screen.queryByText('React/TypeScriptを使用したフロントエンド開発業務です。')
      ).not.toBeInTheDocument();
    });

    it('should not render match score when not provided', () => {
      const noScoreFavorite = {
        ...mockFavorite,
        job: {
          ...mockFavorite.job,
          score: undefined,
        },
      };

      render(
        <FavoriteCard
          favorite={noScoreFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      expect(screen.queryByText(/マッチ度:/)).not.toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have proper semantic structure', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      // Check for links
      const titleLink = screen.getByRole('link', { name: /フロントエンドエンジニア/ });
      const detailLink = screen.getByRole('link', { name: /詳細を見る/ });

      expect(titleLink).toBeInTheDocument();
      expect(detailLink).toBeInTheDocument();

      // Check for buttons
      const removeButton = screen.getByRole('button', { name: /お気に入りから削除/ });
      const applyButton = screen.getByRole('button', { name: /応募する/ });

      expect(removeButton).toBeInTheDocument();
      expect(applyButton).toBeInTheDocument();
    });

    it('should have proper button titles', () => {
      render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const removeButton = screen.getByTitle('お気に入りから削除');
      expect(removeButton).toBeInTheDocument();
    });
  });

  describe('Layout and Styling', () => {
    it('should apply proper CSS classes for grid layout', () => {
      const { container } = render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const card = container.firstChild;
      expect(card).toHaveClass('bg-white', 'rounded-lg', 'shadow-sm');
    });

    it('should have hover effects', () => {
      const { container } = render(
        <FavoriteCard
          favorite={mockFavorite}
          onRemoveFavorite={mockOnRemoveFavorite}
          onApplyToJob={mockOnApplyToJob}
        />
      );

      const card = container.firstChild;
      expect(card).toHaveClass('hover:shadow-md');
    });
  });
});