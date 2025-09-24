'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';
import AdminLayout from '@/components/admin/AdminLayout';
import LoadingSpinner from '@/components/common/LoadingSpinner';
import {
  UsersIcon,
  BriefcaseIcon,
  DocumentTextIcon,
  ChartBarIcon,
  ArrowTrendingUpIcon,
} from '@heroicons/react/24/outline';

interface Analytics {
  total_jobs: number;
  total_users: number;
  total_applications: number;
  new_applications_today: number;
  popular_job_types: Array<{ name: string; count: number }>;
  recent_activity: Array<{
    id: number;
    type: string;
    description: string;
    created_at: string;
  }>;
}

export default function AdminDashboardPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      loadAnalytics();
    }
  }, [isAuthenticated, authLoading]);

  const loadAnalytics = async () => {
    try {
      setLoading(true);
      const response = await apiClient.getAdminAnalytics();
      if (response.success && response.data) {
        setAnalytics(response.data);
      } else {
        // Mock data for development
        setAnalytics({
          total_jobs: 1245,
          total_users: 2834,
          total_applications: 567,
          new_applications_today: 23,
          popular_job_types: [
            { name: 'エンジニア', count: 145 },
            { name: 'デザイナー', count: 89 },
            { name: 'マーケティング', count: 76 },
            { name: 'セールス', count: 65 },
            { name: 'カスタマーサポート', count: 42 },
          ],
          recent_activity: [
            {
              id: 1,
              type: 'application',
              description: '新しい応募: フロントエンドエンジニア',
              created_at: new Date().toISOString(),
            },
            {
              id: 2,
              type: 'user_registration',
              description: '新規ユーザー登録: user@example.com',
              created_at: new Date(Date.now() - 3600000).toISOString(),
            },
            {
              id: 3,
              type: 'job_posted',
              description: '新規求人投稿: バックエンドエンジニア',
              created_at: new Date(Date.now() - 7200000).toISOString(),
            },
          ],
        });
      }
    } catch (error) {
      setError('分析データの取得に失敗しました');
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('ja-JP', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (authLoading || loading) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center h-64">
          <LoadingSpinner />
        </div>
      </AdminLayout>
    );
  }

  if (error) {
    return (
      <AdminLayout>
        <div className="text-center py-12">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            エラーが発生しました
          </h2>
          <p className="text-gray-600 mb-8">{error}</p>
          <button
            onClick={loadAnalytics}
            className="bg-primary-600 text-white px-6 py-3 rounded-md hover:bg-primary-700 transition-colors"
          >
            再試行
          </button>
        </div>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">ダッシュボード</h1>
          <p className="mt-1 text-gray-600">
            システム全体の概要と最近のアクティビティ
          </p>
        </div>

        {/* Statistics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <div className="flex items-center">
              <div className="p-2 bg-blue-100 rounded-lg">
                <BriefcaseIcon className="h-6 w-6 text-blue-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">総求人数</p>
                <p className="text-2xl font-bold text-gray-900">
                  {analytics?.total_jobs.toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <div className="flex items-center">
              <div className="p-2 bg-green-100 rounded-lg">
                <UsersIcon className="h-6 w-6 text-green-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">総ユーザー数</p>
                <p className="text-2xl font-bold text-gray-900">
                  {analytics?.total_users.toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <div className="flex items-center">
              <div className="p-2 bg-purple-100 rounded-lg">
                <DocumentTextIcon className="h-6 w-6 text-purple-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">総応募数</p>
                <p className="text-2xl font-bold text-gray-900">
                  {analytics?.total_applications.toLocaleString()}
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <div className="flex items-center">
              <div className="p-2 bg-orange-100 rounded-lg">
                <ArrowTrendingUpIcon className="h-6 w-6 text-orange-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">今日の応募</p>
                <p className="text-2xl font-bold text-gray-900">
                  {analytics?.new_applications_today}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Popular Job Types */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              人気の職種
            </h2>
            <div className="space-y-3">
              {analytics?.popular_job_types.map((jobType, index) => (
                <div key={index} className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">{jobType.name}</span>
                  <div className="flex items-center">
                    <div className="w-20 bg-gray-200 rounded-full h-2 mr-3">
                      <div
                        className="bg-primary-600 h-2 rounded-full"
                        style={{
                          width: `${(jobType.count / (analytics?.popular_job_types[0]?.count || 1)) * 100}%`,
                        }}
                      />
                    </div>
                    <span className="text-sm font-medium text-gray-900">
                      {jobType.count}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Activity */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              最近のアクティビティ
            </h2>
            <div className="space-y-4">
              {analytics?.recent_activity.map((activity) => (
                <div key={activity.id} className="flex items-start">
                  <div className="flex-shrink-0">
                    <div className="w-2 h-2 bg-primary-600 rounded-full mt-2" />
                  </div>
                  <div className="ml-3">
                    <p className="text-sm text-gray-900">{activity.description}</p>
                    <p className="text-xs text-gray-500">
                      {formatDate(activity.created_at)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AdminLayout>
  );
}