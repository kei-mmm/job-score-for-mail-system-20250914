'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { apiClient } from '@/lib/api';
import { User } from '@/types';

interface AuthGuardProps {
  children: React.ReactNode;
  fallback?: React.ReactNode;
  requireAuth?: boolean;
}

export default function AuthGuard({
  children,
  fallback = <AuthLoading />,
  requireAuth = true
}: AuthGuardProps) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const token = localStorage.getItem('auth_token');

      if (!token) {
        if (requireAuth) {
          router.push('/login');
          return;
        }
        setIsLoading(false);
        return;
      }

      const response = await apiClient.getCurrentUser();

      if (response.success && response.data) {
        setUser(response.data);
        setIsAuthenticated(true);
      } else {
        // Token is invalid, clear it
        localStorage.removeItem('auth_token');
        if (requireAuth) {
          router.push('/login');
          return;
        }
      }
    } catch (error) {
      console.error('Auth check failed:', error);
      localStorage.removeItem('auth_token');
      if (requireAuth) {
        router.push('/login');
        return;
      }
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return fallback;
  }

  if (requireAuth && !isAuthenticated) {
    return null; // Will redirect to login
  }

  return (
    <AuthContext.Provider value={{ user, isAuthenticated, checkAuth }}>
      {children}
    </AuthContext.Provider>
  );
}

// Loading component
function AuthLoading() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mx-auto"></div>
        <p className="mt-4 text-gray-600">認証情報を確認中...</p>
      </div>
    </div>
  );
}

// Auth Context
import { createContext, useContext } from 'react';

interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  checkAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthGuard');
  }
  return context;
}