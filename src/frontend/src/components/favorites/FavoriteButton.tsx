'use client';

import { useState, useEffect } from 'react';
import { HeartIcon } from '@heroicons/react/24/outline';
import { HeartIcon as HeartSolidIcon } from '@heroicons/react/24/solid';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api';

interface FavoriteButtonProps {
  jobId: number;
  className?: string;
  iconSize?: string;
}

export default function FavoriteButton({
  jobId,
  className = '',
  iconSize = 'h-5 w-5'
}: FavoriteButtonProps) {
  const { isAuthenticated } = useAuth();
  const [isFavorited, setIsFavorited] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (isAuthenticated) {
      checkFavoriteStatus();
    }
  }, [isAuthenticated, jobId]);

  const checkFavoriteStatus = async () => {
    try {
      const response = await apiClient.getFavorites();
      if (response.success && response.data) {
        const isFav = response.data.some((fav: any) => fav.job_id === jobId);
        setIsFavorited(isFav);
      }
    } catch (error) {
      console.error('Failed to check favorite status:', error);
    }
  };

  const handleToggleFavorite = async () => {
    if (!isAuthenticated) {
      alert('お気に入りに追加するにはログインが必要です');
      return;
    }

    if (isLoading) return;

    setIsLoading(true);
    try {
      if (isFavorited) {
        const response = await apiClient.removeFromFavorites(jobId);
        if (response.success) {
          setIsFavorited(false);
        }
      } else {
        const response = await apiClient.addToFavorites(jobId);
        if (response.success) {
          setIsFavorited(true);
        }
      }
    } catch (error) {
      console.error('Failed to toggle favorite:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <button
      onClick={handleToggleFavorite}
      disabled={isLoading}
      className={`
        inline-flex items-center justify-center p-2 rounded-full transition-colors
        ${isFavorited
          ? 'text-red-500 hover:text-red-700 hover:bg-red-50'
          : 'text-gray-400 hover:text-red-500 hover:bg-red-50'
        }
        disabled:opacity-50
        ${className}
      `}
      title={isFavorited ? 'お気に入りから削除' : 'お気に入りに追加'}
    >
      {isLoading ? (
        <div className={`border-2 border-gray-400 border-t-transparent rounded-full animate-spin ${iconSize}`} />
      ) : isFavorited ? (
        <HeartSolidIcon className={iconSize} />
      ) : (
        <HeartIcon className={iconSize} />
      )}
    </button>
  );
}