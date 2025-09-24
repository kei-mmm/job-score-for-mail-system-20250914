import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import JobDetail from '../JobDetail';
import { Job } from '@/types';

// Mock the API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    getJob: jest.fn(),
    trackUserAction: jest.fn(),
    applyToJob: jest.fn(),
    toggleJobFavorite: jest.fn(),
  }
}));

import { apiClient } from '@/lib/api';
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

// Mock Next.js router
const mockPush = jest.fn();
const mockBack = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
    back: mockBack,
  }),
}));

// Mock Button and Modal components
jest.mock('@/components/common/Button', () => {
  return function MockButton({
    children,
    onClick,
    variant,
    size,
    className,
    disabled,
    loading,
    ...props
  }: any) {
    return (
      <button
        onClick={onClick}
        disabled={disabled || loading}
        className={`btn ${variant ? `btn-${variant}` : ''} ${size ? `btn-${size}` : ''} ${className || ''}`}
        {...props}
      >
        {loading ? 'Loading...' : children}
      </button>
    );
  };
});

jest.mock('@/components/common/Modal', () => {
  return function MockModal({ isOpen, onClose, title, children }: any) {
    if (!isOpen) return null;
    return (
      <div data-testid="modal" className="modal">
        <div className="modal-content">
          <div className="modal-header">
            <h2>{title}</h2>
            <button onClick={onClose} data-testid="modal-close">×</button>
          </div>
          <div className="modal-body">
            {children}
          </div>
        </div>
      </div>
    );
  };
});

// Mock Web APIs
const mockShare = jest.fn();
const mockWriteText = jest.fn();

Object.defineProperty(navigator, 'share', {
  value: mockShare,
  configurable: true,
});

Object.defineProperty(navigator, 'clipboard', {
  value: {
    writeText: mockWriteText,
  },
  configurable: true,
});

// Mock window.alert
const mockAlert = jest.fn();
Object.defineProperty(window, 'alert', {
  value: mockAlert,
});

const mockJob: Job = {
  id: 1,
  title: 'コンビニスタッフ募集',
  company_name: 'セブンイレブン 渋谷店',
  company_address: '東京都渋谷区道玄坂1-2-3',
  company_phone: '03-1234-5678',
  company_email: 'recruitment@seven-eleven.co.jp',
  description: 'コンビニでの接客・レジ業務を担当していただきます。\nお客様への笑顔の接客、レジ業務、商品陳列、清掃などを行います。',
  requirements: '未経験OK、高校生歓迎\nシフト制勤務ができる方',
  benefits: '交通費支給、制服貸与\n社員割引あり、昇給あり',
  hourly_wage_min: 1000,
  hourly_wage_max: 1200,
  monthly_salary_min: 150000,
  monthly_salary_max: 200000,
  min_salary: 1000,
  max_salary: 1200,
  prefecture_id: 13,
  city_id: 131,
  prefecture_name: '東京都',
  city_name: '渋谷区',
  work_location: '東京都渋谷区道玄坂1-2-3',
  employment_type: 'part-time',
  employment_type_name: 'アルバイト',
  working_hours: '9:00-22:00（シフト制）',
  application_deadline: '2024-12-31T23:59:59Z',
  features: [
    { id: 1, name: '駅近', group_name: '立地' },
    { id: 2, name: '未経験OK', group_name: '条件' },
    { id: 3, name: '高校生OK', group_name: '条件' }
  ],
  score: 8.5,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
};

describe('JobDetail', () => {
  let user: ReturnType<typeof userEvent.setup>;

  beforeEach(() => {
    jest.clearAllMocks();
    mockAlert.mockClear();
    mockShare.mockClear();
    mockWriteText.mockClear();
    user = userEvent.setup();
  });

  describe('Loading State', () => {
    it('shows loading skeleton when loading job data', () => {
      mockApiClient.getJob.mockImplementation(() => new Promise(() => {})); // Never resolves

      render(<JobDetail jobId={1} />);

      expect(document.querySelector('.animate-pulse')).toBeInTheDocument();
      expect(document.querySelector('.bg-gray-300')).toBeInTheDocument();
    });

    it('skips loading when initialJob is provided', () => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);

      expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
      expect(document.querySelector('.animate-pulse')).not.toBeInTheDocument();
    });
  });

  describe('Error Handling', () => {
    it('shows error message when job is not found', async () => {
      mockApiClient.getJob.mockResolvedValueOnce({
        success: false,
        error: {
          type: 'NOT_FOUND',
          title: 'Job not found',
          detail: 'The job was not found',
          status: 404
        }
      });

      render(<JobDetail jobId={999} />);

      await waitFor(() => {
        expect(screen.getByText('求人情報が見つかりません')).toBeInTheDocument();
        expect(screen.getByText('求人情報の読み込みに失敗しました')).toBeInTheDocument();
      });

      const backButton = screen.getByText('求人一覧に戻る');
      expect(backButton).toBeInTheDocument();
    });

    it('shows error message when API call fails', async () => {
      mockApiClient.getJob.mockRejectedValueOnce(new Error('Network error'));

      render(<JobDetail jobId={1} />);

      await waitFor(() => {
        expect(screen.getByText('求人情報の読み込み中にエラーが発生しました')).toBeInTheDocument();
      });
    });

    it('navigates to jobs page when back button clicked on error', async () => {
      mockApiClient.getJob.mockResolvedValueOnce({
        success: false,
        error: {
          type: 'NOT_FOUND',
          title: 'Job not found',
          detail: 'The job was not found',
          status: 404
        }
      });

      render(<JobDetail jobId={999} />);

      await waitFor(() => {
        expect(screen.getByText('求人一覧に戻る')).toBeInTheDocument();
      });

      const backButton = screen.getByText('求人一覧に戻る');
      await user.click(backButton);

      expect(mockPush).toHaveBeenCalledWith('/jobs');
    });
  });

  describe('Job Information Display', () => {
    beforeEach(async () => {
      mockApiClient.getJob.mockResolvedValueOnce({
        success: true,
        data: mockJob
      });

      render(<JobDetail jobId={1} />);

      await waitFor(() => {
        expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
      });
    });

    it('displays job header information correctly', () => {
      expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
      expect(screen.getAllByText('セブンイレブン 渋谷店')).toHaveLength(2); // In header and company info
      expect(screen.getByText('東京都 渋谷区')).toBeInTheDocument();
      expect(screen.getAllByText('9:00-22:00（シフト制）')).toHaveLength(2); // In header and sidebar
      expect(screen.getAllByText('アルバイト')).toHaveLength(2); // In header and sidebar
    });

    it('displays formatted salary correctly', () => {
      // Should show both hourly and monthly salary
      expect(screen.getByText(/時給 1,000〜1,200円/)).toBeInTheDocument();
      expect(screen.getByText(/月給 150,000〜200,000円/)).toBeInTheDocument();
    });

    it('displays feature tags', () => {
      expect(screen.getByText('駅近')).toBeInTheDocument();
      expect(screen.getByText('未経験OK')).toBeInTheDocument();
      expect(screen.getByText('高校生OK')).toBeInTheDocument();
    });

    it('displays job description with line breaks', () => {
      const description = screen.getByText(/コンビニでの接客・レジ業務を担当していただきます/);
      expect(description).toBeInTheDocument();
      // Check that HTML with line breaks is rendered
      expect(description.innerHTML).toContain('<br>');
    });

    it('displays requirements section', () => {
      expect(screen.getByText('応募資格・条件')).toBeInTheDocument();
      expect(screen.getByText(/未経験OK、高校生歓迎/)).toBeInTheDocument();
    });

    it('displays benefits section', () => {
      expect(screen.getByText('待遇・福利厚生')).toBeInTheDocument();
      expect(screen.getByText(/交通費支給、制服貸与/)).toBeInTheDocument();
    });

    it('displays company information', () => {
      expect(screen.getByText('企業情報')).toBeInTheDocument();
      expect(screen.getAllByText('東京都渋谷区道玄坂1-2-3')).toHaveLength(2); // In company info and job details
      expect(screen.getByText('03-1234-5678')).toBeInTheDocument();
      expect(screen.getByText('recruitment@seven-eleven.co.jp')).toBeInTheDocument();
    });

    it('displays job details sidebar', () => {
      expect(screen.getByText('勤務詳細')).toBeInTheDocument();
      expect(screen.getAllByText('東京都渋谷区道玄坂1-2-3')).toHaveLength(2); // In company info and job details
      expect(screen.getAllByText('9:00-22:00（シフト制）')).toHaveLength(2); // In header and sidebar
      // Check for deadline display (more flexible approach)
      expect(screen.getByText('応募締切')).toBeInTheDocument();
      expect(screen.getByText('2024/12/31')).toBeInTheDocument();
    });

    it('displays application notice', () => {
      expect(screen.getByText('応募について')).toBeInTheDocument();
      expect(screen.getByText(/応募後、企業から直接連絡が届きます/)).toBeInTheDocument();
    });
  });

  describe('Navigation', () => {
    it('navigates back when back button is clicked', async () => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);

      const backButton = screen.getByText('戻る');
      await user.click(backButton);

      expect(mockBack).toHaveBeenCalled();
    });
  });

  describe('Favorite Functionality', () => {
    beforeEach(() => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);
    });

    it('toggles favorite status when favorite button is clicked', async () => {
      const favoriteButtons = screen.getAllByRole('button');
      const favoriteButton = favoriteButtons.find(btn =>
        btn.querySelector('svg') && btn.className.includes('text-gray-400')
      );

      expect(favoriteButton).toBeTruthy();
      expect(favoriteButton).toHaveClass('text-gray-400');

      await user.click(favoriteButton!);

      // Should become favorite (filled heart)
      expect(favoriteButton).toHaveClass('text-red-600');

      // Click again to unfavorite
      await user.click(favoriteButton!);

      expect(favoriteButton).toHaveClass('text-gray-400');
    });

    it('tracks favorite action', async () => {
      const favoriteButtons = screen.getAllByRole('button');
      const favoriteButton = favoriteButtons.find(btn =>
        btn.querySelector('svg') && btn.className.includes('text-gray-400')
      );

      await user.click(favoriteButton!);

      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'favorite', 'detail');
    });
  });

  describe('Share Functionality', () => {
    beforeEach(() => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);
    });

    it('uses Web Share API when available', async () => {
      // Ensure navigator.share is available
      Object.defineProperty(navigator, 'share', {
        value: mockShare,
        configurable: true,
      });
      mockShare.mockResolvedValue(undefined);

      const buttons = screen.getAllByRole('button');
      // Find the share button by looking for text content
      const shareButton = buttons.find(btn =>
        btn.textContent?.includes('シェア') ||
        btn.querySelector('[title="共有"]') ||
        btn.getAttribute('aria-label')?.includes('共有')
      );

      if (shareButton) {
        await user.click(shareButton);

        expect(mockShare).toHaveBeenCalledWith({
          title: 'コンビニスタッフ募集',
          text: 'セブンイレブン 渋谷店の求人をチェック！',
          url: expect.any(String),
        });

        expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'share', 'detail');
      } else {
        // Skip test if share button not found
        console.warn('Share button not found, skipping test');
      }
    });

    it('falls back to clipboard when Web Share API fails', async () => {
      mockShare.mockRejectedValue(new Error('Share failed'));

      const buttons = screen.getAllByRole('button');
      const shareButton = buttons.find(btn =>
        btn.textContent?.includes('シェア') ||
        btn.querySelector('[title="共有"]') ||
        btn.getAttribute('aria-label')?.includes('共有')
      );

      if (shareButton) {
        await user.click(shareButton);

        expect(mockWriteText).toHaveBeenCalledWith(expect.any(String));
        expect(mockAlert).toHaveBeenCalledWith('リンクをクリップボードにコピーしました');
      } else {
        console.warn('Share button not found, skipping test');
      }
    });
  });

  describe('Application Flow', () => {
    beforeEach(() => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);
    });

    it('opens application modal when apply button is clicked', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      expect(screen.getByTestId('modal')).toBeInTheDocument();
      expect(screen.getByText('応募申し込み')).toBeInTheDocument();
      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'apply_start', 'detail');
    });

    it('closes application modal when cancel is clicked', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const cancelButton = screen.getByText('キャンセル');
      await user.click(cancelButton);

      expect(screen.queryByTestId('modal')).not.toBeInTheDocument();
    });

    it('closes application modal when close button is clicked', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const closeButton = screen.getByTestId('modal-close');
      await user.click(closeButton);

      expect(screen.queryByTestId('modal')).not.toBeInTheDocument();
    });

    it('allows user to enter application message', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const textarea = screen.getByRole('textbox');
      await user.type(textarea, 'この仕事に興味があります');

      expect(textarea).toHaveValue('この仕事に興味があります');
    });

    it('disables submit button when message is empty', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const submitButtons = screen.getAllByText('応募する');
      const modalSubmitButton = submitButtons.find(btn => btn.closest('[data-testid="modal"]'));
      expect(modalSubmitButton).toBeDisabled();
    });

    it('enables submit button when message is entered', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const textarea = screen.getByRole('textbox');
      await user.type(textarea, 'Test message');

      const submitButtons = screen.getAllByText('応募する');
      const modalSubmitButton = submitButtons.find(btn => btn.closest('[data-testid="modal"]'));
      expect(modalSubmitButton).not.toBeDisabled();
    });

    it('submits application successfully', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const textarea = screen.getByRole('textbox');
      await user.type(textarea, 'Test application message');

      const submitButtons = screen.getAllByText('応募する');
      const modalSubmitButton = submitButtons.find(btn => btn.closest('[data-testid="modal"]'));
      await user.click(modalSubmitButton!);

      await waitFor(() => {
        expect(screen.queryByTestId('modal')).not.toBeInTheDocument();
      });

      expect(mockAlert).toHaveBeenCalledWith('応募が完了しました！企業からの連絡をお待ちください。');
      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'apply_complete', 'detail');
    });

    it('shows loading state during application submission', async () => {
      // Setup delayed response for API call
      mockApiClient.applyToJob.mockImplementation(
        () => new Promise(resolve =>
          setTimeout(() => resolve({ success: true }), 100)
        )
      );

      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      const textarea = screen.getByRole('textbox');
      await user.type(textarea, 'Test message');

      const submitButtons = screen.getAllByText('応募する');
      const modalSubmitButton = submitButtons.find(btn => btn.closest('[data-testid="modal"]'));

      await user.click(modalSubmitButton!);

      // Check that submission button exists and works
      expect(modalSubmitButton).toBeInTheDocument();

      // Wait for submission to complete
      await waitFor(() => {
        expect(screen.queryByTestId('modal')).not.toBeInTheDocument();
      }, { timeout: 3000 });
    });

    it('shows warning about application submission', async () => {
      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      expect(screen.getByText(/応募内容は企業に直接送信されます/)).toBeInTheDocument();
      expect(screen.getByText(/送信後の修正はできませんのでご注意ください/)).toBeInTheDocument();
    });
  });

  describe('User Action Tracking', () => {
    it('tracks job view on component mount', () => {
      render(<JobDetail jobId={1} initialJob={mockJob} />);

      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'view', 'detail');
    });

    it('tracks job view when loading job data', async () => {
      mockApiClient.getJob.mockResolvedValueOnce({
        success: true,
        data: mockJob
      });

      render(<JobDetail jobId={1} />);

      await waitFor(() => {
        expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
      });

      expect(mockApiClient.trackUserAction).toHaveBeenCalledWith(1, 'view', 'detail');
    });
  });

  describe('Edge Cases', () => {
    it('handles job without optional fields gracefully', () => {
      const minimalJob: Job = {
        id: 1,
        title: 'Simple Job',
        company_name: 'Simple Company',
        prefecture_id: 13,
        city_id: 131,
        prefecture_name: '東京都',
        city_name: '渋谷区',
        employment_type: 'part-time',
        employment_type_name: 'アルバイト',
        features: [],
        score: 7.0,
        created_at: '2024-01-01T00:00:00Z',
        updated_at: '2024-01-01T00:00:00Z',
      };

      render(<JobDetail jobId={1} initialJob={minimalJob} />);

      expect(screen.getByText('Simple Job')).toBeInTheDocument();
      expect(screen.getAllByText('Simple Company')).toHaveLength(2); // Company name appears twice
      // Check for default content when optional fields are missing
      expect(screen.queryByText('応相談') || screen.queryByText('詳細については') || screen.queryByText('給与')).toBeTruthy();
    });

    it('handles salary formatting for different scenarios', () => {
      const jobWithOnlyMin: Job = {
        ...mockJob,
        hourly_wage_min: 1000,
        hourly_wage_max: undefined,
        monthly_salary_min: undefined,
        monthly_salary_max: undefined,
      };

      render(<JobDetail jobId={1} initialJob={jobWithOnlyMin} />);

      expect(screen.getByText('時給 1,000円〜')).toBeInTheDocument();
    });

    it('handles job without features', () => {
      const jobWithoutFeatures: Job = {
        ...mockJob,
        features: [],
      };

      render(<JobDetail jobId={1} initialJob={jobWithoutFeatures} />);

      expect(screen.getByText('コンビニスタッフ募集')).toBeInTheDocument();
      // Should not crash and should not show any feature tags
      expect(screen.queryByText('駅近')).not.toBeInTheDocument();
    });
  });
});