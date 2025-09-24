/**
 * FavoriteButton コンポーネントテスト - お気に入りボタン機能の包括的なテスト
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { ReactNode } from 'react';
import FavoriteButton from '../FavoriteButton';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';

// Mock useAuth hook
jest.mock('@/hooks/useAuth', () => ({
  useAuth: jest.fn(),
}));

// Mock API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    getFavorites: jest.fn(),
    addToFavorites: jest.fn(),
    removeFromFavorites: jest.fn(),
  },
}));

const mockUseAuth = useAuth as jest.MockedFunction<typeof useAuth>;
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

// Mock window.alert
const mockAlert = jest.fn();
Object.defineProperty(window, 'alert', {
  value: mockAlert,
});

describe('FavoriteButton', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
    mockAlert.mockClear();
  });

  describe('Authentication State - Not Authenticated', () => {
    beforeEach(() => {
      mockUseAuth.mockReturnValue({
        isAuthenticated: false,
        user: null,
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });
    });

    it('should render unfavorited state when not authenticated', () => {
      render(<FavoriteButton jobId={123} />);

      const button = screen.getByRole('button');
      expect(button).toBeInTheDocument();
      expect(button).toHaveClass('text-gray-400');
    });

    it('should show alert when clicking while not authenticated', async () => {
      render(<FavoriteButton jobId={123} />);

      const button = screen.getByRole('button');
      await user.click(button);

      expect(mockAlert).toHaveBeenCalledWith(
        'お気に入りに追加するにはログインが必要です'
      );
      expect(mockApiClient.getFavorites).not.toHaveBeenCalled();
    });

    it('should not check favorite status when not authenticated', () => {
      render(<FavoriteButton jobId={123} />);

      expect(mockApiClient.getFavorites).not.toHaveBeenCalled();
    });
  });

  describe('Authentication State - Authenticated', () => {
    beforeEach(() => {
      mockUseAuth.mockReturnValue({
        isAuthenticated: true,
        user: { id: 1, email: 'test@example.com' },
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });
    });

    describe('Initial State Loading', () => {
      it('should check favorite status on mount when authenticated', async () => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [{ job_id: 123 }, { job_id: 456 }],
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(mockApiClient.getFavorites).toHaveBeenCalled();
        });
      });

      it('should set favorited state when job is in favorites list', async () => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [{ job_id: 123 }, { job_id: 456 }],
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          const button = screen.getByRole('button');
          expect(button).toHaveClass('text-red-500');
        });
      });

      it('should set unfavorited state when job is not in favorites list', async () => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [{ job_id: 456 }, { job_id: 789 }],
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          const button = screen.getByRole('button');
          expect(button).toHaveClass('text-gray-400');
        });
      });

      it('should handle getFavorites API failure gracefully', async () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
        mockApiClient.getFavorites.mockRejectedValue(new Error('API Error'));

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(consoleSpy).toHaveBeenCalledWith(
            'Failed to check favorite status:',
            expect.any(Error)
          );
        });

        consoleSpy.mockRestore();
      });
    });

    describe('Add to Favorites', () => {
      beforeEach(() => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [], // Not favorited initially
        });
      });

      it('should add to favorites when clicking unfavorited button', async () => {
        mockApiClient.addToFavorites.mockResolvedValue({
          success: true,
          data: {},
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-gray-400');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        expect(mockApiClient.addToFavorites).toHaveBeenCalledWith(123);

        await waitFor(() => {
          expect(button).toHaveClass('text-red-500');
        });
      });

      it('should handle add to favorites API failure', async () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
        mockApiClient.addToFavorites.mockRejectedValue(new Error('API Error'));

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-gray-400');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        await waitFor(() => {
          expect(consoleSpy).toHaveBeenCalledWith(
            'Failed to toggle favorite:',
            expect.any(Error)
          );
        });

        // Should remain unfavorited
        expect(button).toHaveClass('text-gray-400');

        consoleSpy.mockRestore();
      });

      it('should not change state when add API returns failure', async () => {
        mockApiClient.addToFavorites.mockResolvedValue({
          success: false,
          error: {
            type: 'favorite_error',
            title: 'エラー',
            detail: 'Failed to add',
            status: 400,
          },
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-gray-400');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        await waitFor(() => {
          // Should remain unfavorited
          expect(button).toHaveClass('text-gray-400');
        });
      });
    });

    describe('Remove from Favorites', () => {
      beforeEach(() => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [{ job_id: 123 }], // Favorited initially
        });
      });

      it('should remove from favorites when clicking favorited button', async () => {
        mockApiClient.removeFromFavorites.mockResolvedValue({
          success: true,
          data: {},
        });

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-red-500');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        expect(mockApiClient.removeFromFavorites).toHaveBeenCalledWith(123);

        await waitFor(() => {
          expect(button).toHaveClass('text-gray-400');
        });
      });

      it('should handle remove from favorites API failure', async () => {
        const consoleSpy = jest.spyOn(console, 'error').mockImplementation();
        mockApiClient.removeFromFavorites.mockRejectedValue(new Error('API Error'));

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-red-500');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        await waitFor(() => {
          expect(consoleSpy).toHaveBeenCalledWith(
            'Failed to toggle favorite:',
            expect.any(Error)
          );
        });

        // Should remain favorited
        expect(button).toHaveClass('text-red-500');

        consoleSpy.mockRestore();
      });
    });

    describe('Loading States', () => {
      beforeEach(() => {
        mockApiClient.getFavorites.mockResolvedValue({
          success: true,
          data: [],
        });
      });

      it('should show loading spinner during add operation', async () => {
        let resolveAdd: () => void;
        mockApiClient.addToFavorites.mockImplementation(
          () =>
            new Promise<any>((resolve) => {
              resolveAdd = () => resolve({ success: true, data: {} });
            })
        );

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-gray-400');
        });

        const button = screen.getByRole('button');
        await user.click(button);

        // Should show loading spinner
        expect(button.querySelector('.animate-spin')).toBeInTheDocument();

        resolveAdd!();
        await waitFor(() => {
          expect(button.querySelector('.animate-spin')).not.toBeInTheDocument();
        });
      });

      it('should prevent multiple clicks during loading', async () => {
        let resolveAdd: () => void;
        mockApiClient.addToFavorites.mockImplementation(
          () =>
            new Promise<any>((resolve) => {
              resolveAdd = () => resolve({ success: true, data: {} });
            })
        );

        render(<FavoriteButton jobId={123} />);

        await waitFor(() => {
          expect(screen.getByRole('button')).toHaveClass('text-gray-400');
        });

        const button = screen.getByRole('button');

        // First click
        await user.click(button);
        expect(mockApiClient.addToFavorites).toHaveBeenCalledTimes(1);

        // Second click while loading
        await user.click(button);
        expect(mockApiClient.addToFavorites).toHaveBeenCalledTimes(1); // Should not be called again

        resolveAdd!();
        await waitFor(() => {
          expect(button.querySelector('.animate-spin')).not.toBeInTheDocument();
        });
      });
    });
  });

  describe('Custom Props', () => {
    beforeEach(() => {
      mockUseAuth.mockReturnValue({
        isAuthenticated: true,
        user: { id: 1, email: 'test@example.com' },
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });
    });

    it('should apply custom className', async () => {
      render(<FavoriteButton jobId={123} className="custom-class" />);

      await waitFor(() => {
        const button = screen.getByRole('button');
        expect(button).toHaveClass('custom-class');
      });
    });

    it('should apply custom iconSize', async () => {
      render(<FavoriteButton jobId={123} iconSize="h-8 w-8" />);

      await waitFor(() => {
        const button = screen.getByRole('button');
        const icon = button.querySelector('svg');
        expect(icon).toHaveClass('h-8', 'w-8');
      });
    });

    it('should use default iconSize when not provided', async () => {
      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        const button = screen.getByRole('button');
        const icon = button.querySelector('svg');
        expect(icon).toHaveClass('h-5', 'w-5');
      });
    });
  });

  describe('Accessibility', () => {
    beforeEach(() => {
      mockUseAuth.mockReturnValue({
        isAuthenticated: true,
        user: { id: 1, email: 'test@example.com' },
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });
    });

    it('should have proper title for unfavorited state', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        const button = screen.getByTitle('お気に入りに追加');
        expect(button).toBeInTheDocument();
      });
    });

    it('should have proper title for favorited state', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [{ job_id: 123 }],
      });

      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        const button = screen.getByTitle('お気に入りから削除');
        expect(button).toBeInTheDocument();
      });
    });

    it('should be keyboard accessible', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });
      mockApiClient.addToFavorites.mockResolvedValue({
        success: true,
        data: {},
      });

      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        expect(screen.getByRole('button')).toBeInTheDocument();
      });

      const button = screen.getByRole('button');
      button.focus();
      await user.keyboard('{Enter}');

      expect(mockApiClient.addToFavorites).toHaveBeenCalledWith(123);
    });
  });

  describe('Icon States', () => {
    beforeEach(() => {
      mockUseAuth.mockReturnValue({
        isAuthenticated: true,
        user: { id: 1, email: 'test@example.com' },
        isLoading: false,
        login: jest.fn(),
        register: jest.fn(),
        logout: jest.fn(),
        refreshUser: jest.fn(),
      });
    });

    it('should show outline heart icon when not favorited', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [],
      });

      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        const button = screen.getByRole('button');
        // HeartIcon (outline) should be present
        expect(button.querySelector('svg')).toBeInTheDocument();
        expect(button).toHaveClass('text-gray-400');
      });
    });

    it('should show solid heart icon when favorited', async () => {
      mockApiClient.getFavorites.mockResolvedValue({
        success: true,
        data: [{ job_id: 123 }],
      });

      render(<FavoriteButton jobId={123} />);

      await waitFor(() => {
        const button = screen.getByRole('button');
        // HeartSolidIcon should be present
        expect(button.querySelector('svg')).toBeInTheDocument();
        expect(button).toHaveClass('text-red-500');
      });
    });
  });
});