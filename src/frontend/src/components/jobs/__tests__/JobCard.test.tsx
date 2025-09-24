import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import JobCard from '../JobCard';
import { Job } from '@/types';

// Mock Next.js Link
jest.mock('next/link', () => {
  return ({ children, href, ...props }: any) => {
    return (
      <a href={href} {...props}>
        {children}
      </a>
    );
  };
});

const mockJob: Job = {
  id: 1,
  title: 'コンビニスタッフ募集',
  company_name: 'セブンイレブン 渋谷店',
  company_address: '東京都渋谷区',
  description: 'コンビニでの接客・レジ業務をお任せします',
  requirements: '未経験OK、高校生歓迎',
  benefits: '交通費支給、制服貸与',
  hourly_wage_min: 1000,
  hourly_wage_max: 1200,
  min_salary: 1000,
  max_salary: 1200,
  prefecture_id: 13,
  city_id: 131,
  prefecture_name: '東京都',
  city_name: '渋谷区',
  employment_type: 'part-time',
  employment_type_name: 'アルバイト',
  working_hours: '9:00-22:00',
  feature_codes: '1,2,3',
  features: [
    { id: 1, name: '駅近', group_name: '立地' },
    { id: 2, name: '未経験OK', group_name: '条件' },
    { id: 3, name: '高校生OK', group_name: '条件' }
  ],
  score: 8.5,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

describe('JobCard', () => {
  const user = userEvent.setup();
  const mockOnJobClick = jest.fn();
  const mockOnFavoriteToggle = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders job information correctly', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
    expect(screen.getByText('セブンイレブン 渋谷店')).toBeInTheDocument();
    // Check for location information (either company_address or prefecture + city)
    try {
      expect(screen.getByText('東京都 渋谷区')).toBeInTheDocument();
    } catch {
      // If exact text not found, check for the company_address
      expect(screen.getByText('東京都渋谷区')).toBeInTheDocument();
    }
    expect(screen.getByText('9:00-22:00')).toBeInTheDocument();
    expect(screen.getByText('1,000円 〜 1,200円')).toBeInTheDocument();
  });

  it('displays feature tags', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('駅近')).toBeInTheDocument();
    expect(screen.getByText('未経験OK')).toBeInTheDocument();
    expect(screen.getByText('高校生OK')).toBeInTheDocument();
  });

  it('shows score when showScore is true', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        showScore={true}
      />
    );

    expect(screen.getByText('マッチ度')).toBeInTheDocument();
    expect(screen.getByText('85%')).toBeInTheDocument();
  });

  it('hides score when showScore is false', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        showScore={false}
      />
    );

    expect(screen.queryByText('マッチ度')).not.toBeInTheDocument();
    expect(screen.queryByText('85%')).not.toBeInTheDocument();
  });

  it('calls onJobClick when card is clicked', async () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    const cardLink = screen.getByRole('link');
    await user.click(cardLink);

    expect(mockOnJobClick).toHaveBeenCalledWith(1);
  });

  it('handles favorite toggle correctly', async () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        isFavorite={false}
      />
    );

    const favoriteButton = screen.getByRole('button', { name: /お気に入りに追加/i });
    await user.click(favoriteButton);

    expect(mockOnFavoriteToggle).toHaveBeenCalledWith(1, true);
  });

  it('shows filled heart when isFavorite is true', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        isFavorite={true}
      />
    );

    const favoriteButton = screen.getByRole('button', { name: /お気に入りから削除/i });
    expect(favoriteButton).toBeInTheDocument();
  });

  it('shows empty heart when isFavorite is false', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        isFavorite={false}
      />
    );

    const favoriteButton = screen.getByRole('button', { name: /お気に入りに追加/i });
    expect(favoriteButton).toBeInTheDocument();
  });

  it('prevents event propagation when favorite button is clicked', async () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        isFavorite={false}
      />
    );

    const favoriteButton = screen.getByRole('button', { name: /お気に入りに追加/i });
    await user.click(favoriteButton);

    expect(mockOnFavoriteToggle).toHaveBeenCalledWith(1, true);
    expect(mockOnJobClick).not.toHaveBeenCalled();
  });

  it('formats salary correctly for different scenarios', () => {
    const jobWithSameSalary = {
      ...mockJob,
      min_salary: 1200,
      max_salary: 1200,
    };

    render(
      <JobCard
        job={jobWithSameSalary}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('1,200円')).toBeInTheDocument();
  });

  it('formats salary correctly when only min salary is provided', () => {
    const jobWithMinSalary = {
      ...mockJob,
      min_salary: 1000,
      max_salary: 0,
    };

    render(
      <JobCard
        job={jobWithMinSalary}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('1,000円〜')).toBeInTheDocument();
  });

  it('handles empty feature codes gracefully', () => {
    const jobWithoutFeatures = {
      ...mockJob,
      feature_codes: '',
      features: [],
    };

    render(
      <JobCard
        job={jobWithoutFeatures}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    // Should not crash and should not show any feature tags
    expect(screen.queryByText('駅近')).not.toBeInTheDocument();
  });

  it('has proper link to job detail page', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    const cardLink = screen.getByRole('link');
    expect(cardLink).toHaveAttribute('href', '/jobs/1');
  });

  it('is accessible with proper ARIA labels', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
        isFavorite={false}
      />
    );

    const favoriteButton = screen.getByRole('button', { name: /お気に入りに追加/i });
    expect(favoriteButton).toHaveAttribute('aria-label');
  });

  it('displays employment type when provided', () => {
    render(
      <JobCard
        job={mockJob}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('/ アルバイト')).toBeInTheDocument();
  });

  // Coverage tests for feature code mapping
  it('maps feature codes to display names correctly', () => {
    const jobWithMappedFeatures = {
      ...mockJob,
      feature_codes: '1,2,3,4,5', // Should map to specific feature names
      features: [], // Use feature_codes instead
    };

    render(
      <JobCard
        job={jobWithMappedFeatures}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    // Should show first 3 mapped features
    expect(screen.getByText('未経験OK')).toBeInTheDocument();
    expect(screen.getByText('駅近')).toBeInTheDocument();
    expect(screen.getByText('高時給')).toBeInTheDocument();
  });

  it('handles feature codes with whitespace', () => {
    const jobWithSpacedFeatures = {
      ...mockJob,
      feature_codes: ' 1 , 2 , 3 ', // Codes with spaces
      features: [],
    };

    render(
      <JobCard
        job={jobWithSpacedFeatures}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    expect(screen.getByText('未経験OK')).toBeInTheDocument();
    expect(screen.getByText('駅近')).toBeInTheDocument();
    expect(screen.getByText('高時給')).toBeInTheDocument();
  });

  it('limits feature tags to maximum of 3', () => {
    const jobWithManyFeatures = {
      ...mockJob,
      feature_codes: '1,2,3,4,5,6,7,8,9,10', // 10 features
      features: [],
    };

    render(
      <JobCard
        job={jobWithManyFeatures}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    // Should only show first 3
    expect(screen.getByText('未経験OK')).toBeInTheDocument();
    expect(screen.getByText('駅近')).toBeInTheDocument();
    expect(screen.getByText('高時給')).toBeInTheDocument();
    // Should not show the 4th and beyond
    expect(screen.queryByText('週1日〜')).not.toBeInTheDocument();
  });

  it('handles invalid feature codes gracefully', () => {
    const jobWithInvalidFeatures = {
      ...mockJob,
      feature_codes: '1,invalid,2,999', // Mix of valid and invalid codes
      features: [],
    };

    render(
      <JobCard
        job={jobWithInvalidFeatures}
        onJobClick={mockOnJobClick}
        onFavoriteToggle={mockOnFavoriteToggle}
      />
    );

    // Should show valid features, ignore invalid ones
    expect(screen.getByText('未経験OK')).toBeInTheDocument();
    expect(screen.getByText('駅近')).toBeInTheDocument();
  });
});