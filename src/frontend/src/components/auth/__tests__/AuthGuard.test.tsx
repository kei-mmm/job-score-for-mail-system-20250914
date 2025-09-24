import { render, screen, waitFor, act } from '@testing-library/react';
import '@testing-library/jest-dom';
import AuthGuard, { useAuth } from '../AuthGuard';

// Mock the API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    getCurrentUser: jest.fn(),
  }
}));

import { apiClient } from '@/lib/api';
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

// Mock Next.js router
const mockPush = jest.fn();
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

// Mock localStorage
const mockLocalStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn(),
};
Object.defineProperty(window, 'localStorage', {
  value: mockLocalStorage,
});

// Test component to test useAuth hook
function TestComponent() {
  const { user, isAuthenticated, checkAuth } = useAuth();
  return (
    <div>
      <div data-testid="user-email">{user?.email || 'No user'}</div>
      <div data-testid="is-authenticated">{isAuthenticated ? 'authenticated' : 'not authenticated'}</div>
      <button onClick={checkAuth} data-testid="check-auth">Check Auth</button>
    </div>
  );
}

describe('AuthGuard', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockApiClient.getCurrentUser.mockClear();
    mockLocalStorage.getItem.mockClear();
    mockLocalStorage.removeItem.mockClear();
    mockPush.mockClear();
    // Suppress console.error for expected errors in tests
    jest.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  describe('Authentication Flow', () => {
    it('shows loading fallback initially', () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');

      render(
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      expect(screen.getByText('認証情報を確認中...')).toBeInTheDocument();
      // Check for loading spinner by class since it doesn't have role="status"
      const spinner = document.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
    });

    it('renders children when authenticated successfully', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockResolvedValueOnce({
        success: true,
        data: {
          user_id: '1',
          email: 'test@example.com',
          age_range: '20-29',
          gender: 'male',
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        }
      });

      render(
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByText('Protected Content')).toBeInTheDocument();
      });

      expect(mockApiClient.getCurrentUser).toHaveBeenCalled();
      expect(mockPush).not.toHaveBeenCalled();
    });

    it('redirects to login when no token and requireAuth is true', async () => {
      mockLocalStorage.getItem.mockReturnValue(null);

      render(
        <AuthGuard requireAuth={true}>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });

      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
    });

    it('renders children when no token and requireAuth is false', async () => {
      mockLocalStorage.getItem.mockReturnValue(null);

      render(
        <AuthGuard requireAuth={false}>
          <div>Public Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByText('Public Content')).toBeInTheDocument();
      });

      expect(mockPush).not.toHaveBeenCalled();
    });

    it('redirects to login when API returns invalid token', async () => {
      mockLocalStorage.getItem.mockReturnValue('invalid-token');
      mockApiClient.getCurrentUser.mockResolvedValueOnce({
        success: false,
        error: {
          type: 'AUTHENTICATION_ERROR',
          title: 'Invalid token',
          detail: 'Token is expired or invalid',
          status: 401
        }
      });

      render(
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });

      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
      expect(screen.queryByText('Protected Content')).not.toBeInTheDocument();
    });

    it('handles API error gracefully', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockRejectedValueOnce(new Error('Network error'));

      render(
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });

      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
      expect(console.error).toHaveBeenCalledWith('Auth check failed:', expect.any(Error));
    });

    it('does not redirect on API error when requireAuth is false', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockRejectedValueOnce(new Error('Network error'));

      render(
        <AuthGuard requireAuth={false}>
          <div>Public Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByText('Public Content')).toBeInTheDocument();
      });

      expect(mockPush).not.toHaveBeenCalled();
      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
    });
  });

  describe('Custom Fallback', () => {
    it('renders custom fallback during loading', () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');

      const CustomFallback = () => <div>Custom Loading...</div>;

      render(
        <AuthGuard fallback={<CustomFallback />}>
          <div>Protected Content</div>
        </AuthGuard>
      );

      expect(screen.getByText('Custom Loading...')).toBeInTheDocument();
      expect(screen.queryByText('認証情報を確認中...')).not.toBeInTheDocument();
    });
  });

  describe('Auth Context', () => {
    it('provides auth context to children', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockResolvedValueOnce({
        success: true,
        data: {
          user_id: '1',
          email: 'test@example.com',
          age_range: '20-29',
          gender: 'male',
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        }
      });

      render(
        <AuthGuard>
          <TestComponent />
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByTestId('user-email')).toHaveTextContent('test@example.com');
        expect(screen.getByTestId('is-authenticated')).toHaveTextContent('authenticated');
      });
    });

    it('updates context when checkAuth is called', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: true,
        data: {
          user_id: '1',
          email: 'test@example.com',
          age_range: '20-29',
          gender: 'male',
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        }
      });

      render(
        <AuthGuard>
          <TestComponent />
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByTestId('is-authenticated')).toHaveTextContent('authenticated');
      });

      // Clear the mock and set up new response
      mockApiClient.getCurrentUser.mockClear();
      mockApiClient.getCurrentUser.mockResolvedValueOnce({
        success: true,
        data: {
          user_id: '2',
          email: 'updated@example.com',
          age_range: '30-39',
          gender: 'female',
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        }
      });

      const checkAuthButton = screen.getByTestId('check-auth');
      await act(async () => {
        checkAuthButton.click();
      });

      await waitFor(() => {
        expect(screen.getByTestId('user-email')).toHaveTextContent('updated@example.com');
      });

      expect(mockApiClient.getCurrentUser).toHaveBeenCalledTimes(1);
    });

    it('provides unauthenticated context when no token', async () => {
      mockLocalStorage.getItem.mockReturnValue(null);

      render(
        <AuthGuard requireAuth={false}>
          <TestComponent />
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByTestId('user-email')).toHaveTextContent('No user');
        expect(screen.getByTestId('is-authenticated')).toHaveTextContent('not authenticated');
      });
    });
  });

  describe('useAuth Hook', () => {
    it('throws error when used outside AuthGuard', () => {
      // Suppress console.error for this expected error
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation(() => {});

      expect(() => {
        render(<TestComponent />);
      }).toThrow('useAuth must be used within an AuthGuard');

      consoleSpy.mockRestore();
    });
  });

  describe('Loading Component', () => {
    it('renders loading spinner with proper styling', () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');

      render(
        <AuthGuard>
          <div>Content</div>
        </AuthGuard>
      );

      const spinner = document.querySelector('.animate-spin');
      expect(spinner).toBeInTheDocument();
      expect(spinner).toHaveClass('animate-spin', 'rounded-full', 'border-b-2', 'border-primary-600');
      expect(screen.getByText('認証情報を確認中...')).toBeInTheDocument();
    });

    it('applies correct styling classes', () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');

      render(
        <AuthGuard>
          <div>Content</div>
        </AuthGuard>
      );

      const container = screen.getByText('認証情報を確認中...').closest('div');
      expect(container?.parentElement).toHaveClass('min-h-screen', 'flex', 'items-center', 'justify-center', 'bg-gray-50');
    });
  });

  describe('Edge Cases', () => {
    it('handles multiple rapid auth checks', async () => {
      mockLocalStorage.getItem.mockReturnValue('valid-token');
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: true,
        data: {
          user_id: '1',
          email: 'test@example.com',
          age_range: '20-29',
          gender: 'male',
          is_active: true,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        }
      });

      render(
        <AuthGuard>
          <TestComponent />
        </AuthGuard>
      );

      await waitFor(() => {
        expect(screen.getByTestId('is-authenticated')).toHaveTextContent('authenticated');
      });

      const checkAuthButton = screen.getByTestId('check-auth');

      // Trigger multiple rapid calls
      await act(async () => {
        checkAuthButton.click();
        checkAuthButton.click();
        checkAuthButton.click();
      });

      // Should still work correctly
      await waitFor(() => {
        expect(screen.getByTestId('is-authenticated')).toHaveTextContent('authenticated');
      });
    });

    it('handles localStorage being unavailable', async () => {
      // Mock localStorage to throw an error
      mockLocalStorage.getItem.mockImplementation(() => {
        throw new Error('localStorage not available');
      });

      render(
        <AuthGuard>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });

      expect(console.error).toHaveBeenCalled();
    });

    it('returns null when requireAuth is true and not authenticated after loading', async () => {
      mockLocalStorage.getItem.mockReturnValue('invalid-token');
      mockApiClient.getCurrentUser.mockResolvedValueOnce({
        success: false,
        error: {
          type: 'AUTHENTICATION_ERROR',
          title: 'Invalid token',
          detail: 'Token is expired',
          status: 401
        }
      });

      const { container } = render(
        <AuthGuard requireAuth={true}>
          <div>Protected Content</div>
        </AuthGuard>
      );

      await waitFor(() => {
        expect(mockPush).toHaveBeenCalledWith('/login');
      });

      // After loading completes and auth fails, should return null (empty container)
      await waitFor(() => {
        expect(container.firstChild).toBeNull();
      });
    });
  });
});