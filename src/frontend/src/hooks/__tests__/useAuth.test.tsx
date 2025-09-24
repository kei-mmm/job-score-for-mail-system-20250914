/**
 * useAuth Hook テスト - 認証フック機能の包括的なテスト
 */

import { renderHook, act, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { AuthProvider, useAuth } from '../useAuth';
import { apiClient } from '@/lib/api';
import { ReactNode } from 'react';

// Mock API client
jest.mock('@/lib/api', () => ({
  apiClient: {
    getCurrentUser: jest.fn(),
    login: jest.fn(),
    register: jest.fn(),
    logout: jest.fn(),
  },
}));

const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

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

// Test wrapper component
const createWrapper = () => {
  return ({ children }: { children: ReactNode }) => (
    <AuthProvider>{children}</AuthProvider>
  );
};

describe('useAuth Hook', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockLocalStorage.getItem.mockReturnValue(null);
  });

  describe('Initial State', () => {
    it('should initialize with correct default values', async () => {
      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);

      // Wait for the initial loading to complete
      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });
    });

    it('should check for existing token on mount', async () => {
      mockLocalStorage.getItem.mockReturnValue('existing_token');
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: true,
        data: { id: 1, email: 'test@example.com' },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(mockApiClient.getCurrentUser).toHaveBeenCalled();
        expect(result.current.user).toEqual({ id: 1, email: 'test@example.com' });
        expect(result.current.isAuthenticated).toBe(true);
        expect(result.current.isLoading).toBe(false);
      });
    });
  });

  describe('Login Function', () => {
    it('should login successfully with valid credentials', async () => {
      mockApiClient.login.mockResolvedValue({
        success: true,
        data: {
          access_token: 'new_token',
          user: { id: 1, email: 'test@example.com' },
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let loginResult: boolean;
      await act(async () => {
        loginResult = await result.current.login('test@example.com', 'password');
      });

      expect(loginResult!).toBe(true);
      expect(result.current.user).toEqual({ id: 1, email: 'test@example.com' });
      expect(result.current.isAuthenticated).toBe(true);
      expect(mockApiClient.login).toHaveBeenCalledWith('test@example.com', 'password');
    });

    it('should handle login failure', async () => {
      mockApiClient.login.mockResolvedValue({
        success: false,
        error: {
          type: 'login_error',
          title: 'ログインエラー',
          detail: 'Invalid credentials',
          status: 401,
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let loginResult: boolean;
      await act(async () => {
        loginResult = await result.current.login('test@example.com', 'wrong_password');
      });

      expect(loginResult!).toBe(false);
      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
    });

    it('should handle login exception', async () => {
      mockApiClient.login.mockRejectedValue(new Error('Network error'));

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let loginResult: boolean;
      await act(async () => {
        loginResult = await result.current.login('test@example.com', 'password');
      });

      expect(loginResult!).toBe(false);
      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
    });
  });

  describe('Register Function', () => {
    it('should register and login successfully', async () => {
      mockApiClient.register.mockResolvedValue({
        success: true,
        data: { id: 1, email: 'newuser@example.com' },
      });
      mockApiClient.login.mockResolvedValue({
        success: true,
        data: {
          access_token: 'new_token',
          user: { id: 1, email: 'newuser@example.com' },
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let registerResult: boolean;
      await act(async () => {
        registerResult = await result.current.register(
          'newuser@example.com',
          'password',
          '25-29',
          '男性'
        );
      });

      expect(registerResult!).toBe(true);
      expect(result.current.user).toEqual({ id: 1, email: 'newuser@example.com' });
      expect(result.current.isAuthenticated).toBe(true);
      expect(mockApiClient.register).toHaveBeenCalledWith(
        'newuser@example.com',
        'password',
        '25-29',
        '男性'
      );
    });

    it('should handle registration failure', async () => {
      mockApiClient.register.mockResolvedValue({
        success: false,
        error: {
          type: 'register_error',
          title: '登録エラー',
          detail: 'Email already exists',
          status: 400,
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let registerResult: boolean;
      await act(async () => {
        registerResult = await result.current.register('existing@example.com', 'password');
      });

      expect(registerResult!).toBe(false);
      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
    });

    it('should handle registration exception', async () => {
      mockApiClient.register.mockRejectedValue(new Error('Network error'));

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      let registerResult: boolean;
      await act(async () => {
        registerResult = await result.current.register('test@example.com', 'password');
      });

      expect(registerResult!).toBe(false);
      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
    });
  });

  describe('Logout Function', () => {
    it('should logout and clear user data', async () => {
      // First login
      mockApiClient.login.mockResolvedValue({
        success: true,
        data: {
          access_token: 'token',
          user: { id: 1, email: 'test@example.com' },
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.login('test@example.com', 'password');
      });

      expect(result.current.isAuthenticated).toBe(true);

      // Then logout
      act(() => {
        result.current.logout();
      });

      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
      expect(mockApiClient.logout).toHaveBeenCalled();
    });
  });

  describe('RefreshUser Function', () => {
    it('should refresh user data successfully', async () => {
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: true,
        data: { id: 1, email: 'refreshed@example.com' },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.refreshUser();
      });

      expect(result.current.user).toEqual({ id: 1, email: 'refreshed@example.com' });
      expect(result.current.isAuthenticated).toBe(true);
      expect(result.current.isLoading).toBe(false);
    });

    it('should clear user data when refresh fails', async () => {
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: false,
        error: {
          type: 'auth_error',
          title: '認証エラー',
          detail: 'Token expired',
          status: 401,
        },
      });

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.refreshUser();
      });

      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
    });

    it('should handle refresh exception', async () => {
      mockApiClient.getCurrentUser.mockRejectedValue(new Error('Network error'));

      const { result } = renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await act(async () => {
        await result.current.refreshUser();
      });

      expect(result.current.user).toBeNull();
      expect(result.current.isAuthenticated).toBe(false);
      expect(mockLocalStorage.removeItem).toHaveBeenCalledWith('auth_token');
    });
  });

  describe('Error Handling', () => {
    it('should throw error when useAuth is used outside AuthProvider', () => {
      expect(() => {
        renderHook(() => useAuth());
      }).toThrow('useAuth must be used within an AuthProvider');
    });
  });

  describe('Token Management', () => {
    it('should not call getCurrentUser when no token exists', async () => {
      mockLocalStorage.getItem.mockReturnValue(null);

      renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(mockApiClient.getCurrentUser).not.toHaveBeenCalled();
      });
    });

    it('should call getCurrentUser when token exists', async () => {
      mockLocalStorage.getItem.mockReturnValue('existing_token');
      mockApiClient.getCurrentUser.mockResolvedValue({
        success: true,
        data: { id: 1, email: 'test@example.com' },
      });

      renderHook(() => useAuth(), {
        wrapper: createWrapper(),
      });

      await waitFor(() => {
        expect(mockApiClient.getCurrentUser).toHaveBeenCalled();
      });
    });
  });
});