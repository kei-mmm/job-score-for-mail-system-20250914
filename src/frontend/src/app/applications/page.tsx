'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';
import LoadingSpinner from '@/components/common/LoadingSpinner';
import ApplicationCard from '@/components/applications/ApplicationCard';

interface Application {
  id: number;
  job_id: number;
  status: string;
  applied_at: string;
  job: {
    id: number;
    title: string;
    company_name: string;
    prefecture_name: string;
    city_name: string;
    employment_type_name: string;
    hourly_wage_min?: number;
    hourly_wage_max?: number;
  };
}

export default function ApplicationsPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [applications, setApplications] = useState<Application[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      loadApplications();
    } else if (!authLoading && !isAuthenticated) {
      setLoading(false);
    }
  }, [isAuthenticated, authLoading]);

  const loadApplications = async () => {
    try {
      setLoading(true);
      const response = await apiClient.getApplications();
      if (response.success && response.data) {
        setApplications(response.data);
      } else {
        setError('応募履歴の取得に失敗しました');
      }
    } catch (error) {
      setError('応募履歴の取得中にエラーが発生しました');
    } finally {
      setLoading(false);
    }
  };

  const handleStatusUpdate = async (applicationId: number, newStatus: string) => {
    try {
      const response = await apiClient.updateApplicationStatus(applicationId, newStatus);
      if (response.success) {
        setApplications(prev =>
          prev.map(app =>
            app.id === applicationId ? { ...app, status: newStatus } : app
          )
        );
      }
    } catch (error) {
      console.error('Status update failed:', error);
    }
  };

  if (authLoading || loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">
            ログインが必要です
          </h1>
          <p className="text-gray-600 mb-8">
            応募履歴を確認するにはログインしてください
          </p>
          <a
            href="/login"
            className="bg-primary-600 text-white px-6 py-3 rounded-md hover:bg-primary-700 transition-colors"
          >
            ログインする
          </a>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">
            エラーが発生しました
          </h1>
          <p className="text-gray-600 mb-8">{error}</p>
          <button
            onClick={loadApplications}
            className="bg-primary-600 text-white px-6 py-3 rounded-md hover:bg-primary-700 transition-colors"
          >
            再試行
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">応募履歴</h1>
          <p className="mt-2 text-gray-600">
            あなたが応募した求人の一覧と状況を確認できます
          </p>
        </div>

        {applications.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-400 text-6xl mb-4">📝</div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              まだ応募していません
            </h2>
            <p className="text-gray-600 mb-8">
              気になる求人に応募してみましょう
            </p>
            <a
              href="/jobs"
              className="bg-primary-600 text-white px-6 py-3 rounded-md hover:bg-primary-700 transition-colors"
            >
              求人を探す
            </a>
          </div>
        ) : (
          <div className="space-y-6">
            {applications.map((application) => (
              <ApplicationCard
                key={application.id}
                application={application}
                onStatusUpdate={handleStatusUpdate}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}