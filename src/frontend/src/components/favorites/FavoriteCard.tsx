'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  HeartIcon,
  MapPinIcon,
  BuildingOfficeIcon,
  ClockIcon,
  CurrencyYenIcon,
  StarIcon,
  CalendarIcon,
} from '@heroicons/react/24/outline';
import { HeartIcon as HeartSolidIcon } from '@heroicons/react/24/solid';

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

interface FavoriteCardProps {
  favorite: Favorite;
  onRemoveFavorite: (jobId: number) => void;
  onApplyToJob: (jobId: number) => void;
}

export default function FavoriteCard({ favorite, onRemoveFavorite, onApplyToJob }: FavoriteCardProps) {
  const [isRemoving, setIsRemoving] = useState(false);
  const [isApplying, setIsApplying] = useState(false);

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('ja-JP', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  };

  const formatWage = (min?: number, max?: number) => {
    if (!min && !max) return '時給応相談';
    if (min && max && min !== max) {
      return `¥${min.toLocaleString()}〜¥${max.toLocaleString()}`;
    }
    return `¥${(min || max)?.toLocaleString()}〜`;
  };

  const handleRemoveFavorite = async () => {
    if (isRemoving) return;

    setIsRemoving(true);
    try {
      await onRemoveFavorite(favorite.job.id);
    } finally {
      setIsRemoving(false);
    }
  };

  const handleApplyToJob = async () => {
    if (isApplying) return;

    setIsApplying(true);
    try {
      await onApplyToJob(favorite.job.id);
    } finally {
      setIsApplying(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden hover:shadow-md transition-shadow">
      <div className="p-6">
        <div className="flex items-start justify-between mb-4">
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              <Link
                href={`/jobs/${favorite.job.id}`}
                className="hover:text-primary-600 transition-colors"
              >
                {favorite.job.title}
              </Link>
            </h3>

            <div className="flex items-center text-gray-600 mb-3">
              <BuildingOfficeIcon className="h-4 w-4 mr-1" />
              <span className="text-sm">{favorite.job.company_name}</span>
            </div>

            {favorite.job.score && (
              <div className="flex items-center mb-3">
                <StarIcon className="h-4 w-4 text-yellow-400 mr-1" />
                <span className="text-sm font-medium text-gray-700">
                  マッチ度: {favorite.job.score.toFixed(1)}
                </span>
              </div>
            )}

            <div className="space-y-2 text-sm text-gray-600">
              <div className="flex items-center">
                <MapPinIcon className="h-4 w-4 mr-1" />
                <span>{favorite.job.prefecture_name} {favorite.job.city_name}</span>
              </div>
              <div className="flex items-center">
                <ClockIcon className="h-4 w-4 mr-1" />
                <span>{favorite.job.employment_type_name}</span>
              </div>
              <div className="flex items-center">
                <CurrencyYenIcon className="h-4 w-4 mr-1" />
                <span>{formatWage(favorite.job.hourly_wage_min, favorite.job.hourly_wage_max)}</span>
              </div>
            </div>

            {favorite.job.description && (
              <p className="text-sm text-gray-600 mt-3 line-clamp-2">
                {favorite.job.description}
              </p>
            )}

            <div className="flex items-center text-gray-500 text-xs mt-3">
              <CalendarIcon className="h-3 w-3 mr-1" />
              <span>お気に入り追加日: {formatDate(favorite.created_at)}</span>
            </div>
          </div>

          <div className="ml-4">
            <button
              onClick={handleRemoveFavorite}
              disabled={isRemoving}
              className="p-2 text-red-500 hover:text-red-700 hover:bg-red-50 rounded-full transition-colors disabled:opacity-50"
              title="お気に入りから削除"
            >
              {isRemoving ? (
                <div className="w-5 h-5 border-2 border-red-500 border-t-transparent rounded-full animate-spin" />
              ) : (
                <HeartSolidIcon className="h-5 w-5" />
              )}
            </button>
          </div>
        </div>

        <div className="flex gap-3">
          <Link
            href={`/jobs/${favorite.job.id}`}
            className="flex-1 bg-gray-100 text-gray-700 px-4 py-2 rounded-md text-sm font-medium hover:bg-gray-200 transition-colors text-center"
          >
            詳細を見る
          </Link>
          <button
            onClick={handleApplyToJob}
            disabled={isApplying}
            className="flex-1 bg-primary-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-primary-700 transition-colors disabled:opacity-50"
          >
            {isApplying ? '応募中...' : '応募する'}
          </button>
        </div>
      </div>
    </div>
  );
}