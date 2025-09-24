'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';
import LoadingSpinner from '@/components/common/LoadingSpinner';
import FavoriteCard from '@/components/favorites/FavoriteCard';

interface Favorite {
  id: number;
  job_id: number;
  created_at: string;
  job: {
    id: number;
    title: string;
    company_name: string;
    prefecture_name: string;
    city_name: string;
    employment_type_name: string;
    hourly_wage_min?: number;
    hourly_wage_max?: number;
    description?: string;
    score?: number;
  };
}

export default function FavoritesPage() {
  const { isAuthenticated, isLoading: authLoading } = useAuth();
  const [favorites, setFavorites] = useState<Favorite[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      loadFavorites();
    } else if (!authLoading && !isAuthenticated) {
      setLoading(false);
    }
  }, [isAuthenticated, authLoading]);

  const loadFavorites = async () => {
    try {
      setLoading(true);
      const response = await apiClient.getFavorites();
      if (response.success && response.data) {
        setFavorites(response.data);
      } else {
        setError('お気に入りの取得に失敗しました');
      }
    } catch (error) {
      setError('お気に入りの取得中にエラーが発生しました');
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveFavorite = async (jobId: number) => {
    try {
      const response = await apiClient.removeFromFavorites(jobId);
      if (response.success) {
        setFavorites(prev => prev.filter(fav => fav.job.id !== jobId));
      }
    } catch (error) {
      console.error('Remove favorite failed:', error);
    }
  };

  const handleApplyToJob = async (jobId: number) => {
    try {
      const response = await apiClient.applyToJob(jobId);
      if (response.success) {
        // Show success message or redirect
        alert('応募が完了しました！');
      }
    } catch (error) {
      console.error('Apply to job failed:', error);
      alert('応募に失敗しました。もう一度お試しください。');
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
            お気に入りを確認するにはログインしてください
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
            onClick={loadFavorites}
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
          <h1 className="text-3xl font-bold text-gray-900">お気に入り</h1>
          <p className="mt-2 text-gray-600">
            あなたがお気に入りに追加した求人の一覧です
          </p>
        </div>

        {favorites.length === 0 ? (
          <div className="text-center py-12">
            <div className="text-gray-400 text-6xl mb-4">❤️</div>
            <h2 className="text-xl font-semibold text-gray-900 mb-2">
              お気に入りがありません
            </h2>
            <p className="text-gray-600 mb-8">
              気になる求人をお気に入りに追加してみましょう
            </p>
            <a
              href="/jobs"
              className="bg-primary-600 text-white px-6 py-3 rounded-md hover:bg-primary-700 transition-colors"
            >
              求人を探す
            </a>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {favorites.map((favorite) => (
              <FavoriteCard
                key={favorite.id}
                favorite={favorite}
                onRemoveFavorite={handleRemoveFavorite}
                onApplyToJob={handleApplyToJob}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}