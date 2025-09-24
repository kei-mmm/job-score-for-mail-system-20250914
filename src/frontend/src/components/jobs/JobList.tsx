'use client';

import { useState } from 'react';
import { Job, SearchResults } from '@/types';
import JobCard from './JobCard';
import Pagination from '@/components/common/Pagination';

interface JobListProps {
  searchResults: SearchResults;
  onPageChange: (page: number) => void;
  onJobClick?: (jobId: number) => void;
  onFavoriteToggle?: (jobId: number, isFavorite: boolean) => void;
  favoriteJobIds?: number[];
  showScore?: boolean;
  isLoading?: boolean;
}

export default function JobList({
  searchResults,
  onPageChange,
  onJobClick,
  onFavoriteToggle,
  favoriteJobIds = [],
  showScore = false,
  isLoading = false
}: JobListProps) {
  const [sortBy, setSortBy] = useState<'score' | 'created_at' | 'salary'>('score');
  const [sortOrder, setSortOrder] = useState<'desc' | 'asc'>('desc');

  const { jobs, total, page, per_page, total_pages } = searchResults;

  const sortedJobs = [...jobs].sort((a, b) => {
    let aValue: number | string;
    let bValue: number | string;

    switch (sortBy) {
      case 'score':
        aValue = a.score || 0;
        bValue = b.score || 0;
        break;
      case 'created_at':
        aValue = new Date(a.created_at).getTime();
        bValue = new Date(b.created_at).getTime();
        break;
      case 'salary':
        aValue = a.max_salary || 0;
        bValue = b.max_salary || 0;
        break;
      default:
        return 0;
    }

    if (sortOrder === 'desc') {
      return aValue > bValue ? -1 : aValue < bValue ? 1 : 0;
    } else {
      return aValue < bValue ? -1 : aValue > bValue ? 1 : 0;
    }
  });

  const handleSortChange = (newSortBy: typeof sortBy) => {
    if (sortBy === newSortBy) {
      setSortOrder(sortOrder === 'desc' ? 'asc' : 'desc');
    } else {
      setSortBy(newSortBy);
      setSortOrder('desc');
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        {[...Array(5)].map((_, index) => (
          <div key={index} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="animate-pulse">
              <div className="flex items-start justify-between mb-4">
                <div className="flex-1">
                  <div className="h-6 bg-gray-200 rounded w-3/4 mb-2"></div>
                  <div className="h-4 bg-gray-200 rounded w-1/2"></div>
                </div>
                <div className="h-6 w-6 bg-gray-200 rounded-full"></div>
              </div>
              <div className="space-y-2 mb-4">
                <div className="h-4 bg-gray-200 rounded w-1/2"></div>
                <div className="h-4 bg-gray-200 rounded w-2/3"></div>
                <div className="h-4 bg-gray-200 rounded w-1/3"></div>
              </div>
              <div className="flex space-x-2 mb-4">
                <div className="h-6 bg-gray-200 rounded-full w-16"></div>
                <div className="h-6 bg-gray-200 rounded-full w-12"></div>
                <div className="h-6 bg-gray-200 rounded-full w-14"></div>
              </div>
              <div className="h-4 bg-gray-200 rounded w-full mb-2"></div>
              <div className="h-4 bg-gray-200 rounded w-4/5"></div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <div className="text-center py-12">
        <div className="mx-auto h-24 w-24 text-gray-400">
          <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>
        <h3 className="mt-4 text-lg font-medium text-gray-900">求人が見つかりませんでした</h3>
        <p className="mt-2 text-gray-500">
          検索条件を変更して再度お試しください。
        </p>
      </div>
    );
  }

  return (
    <div>
      {/* Results Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <p className="text-sm text-gray-700">
            <span className="font-medium">{total.toLocaleString()}</span> 件の求人が見つかりました
            {total > 0 && (
              <span className="ml-2 text-gray-500">
                ({((page - 1) * per_page) + 1} - {Math.min(page * per_page, total)} 件目を表示)
              </span>
            )}
          </p>
        </div>

        {/* Sort Options */}
        <div className="flex items-center space-x-2">
          <span className="text-sm text-gray-500">並び順:</span>
          <select
            value={`${sortBy}_${sortOrder}`}
            onChange={(e) => {
              const [newSortBy, newSortOrder] = e.target.value.split('_') as [typeof sortBy, typeof sortOrder];
              setSortBy(newSortBy);
              setSortOrder(newSortOrder);
            }}
            className="text-sm border border-gray-300 rounded px-2 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            {showScore && <option value="score_desc">マッチ度が高い順</option>}
            <option value="created_at_desc">新着順</option>
            <option value="salary_desc">時給が高い順</option>
            <option value="salary_asc">時給が安い順</option>
          </select>
        </div>
      </div>

      {/* Job Cards */}
      <div className="space-y-4 mb-8">
        {sortedJobs.map((job) => (
          <JobCard
            key={job.id}
            job={job}
            isFavorite={favoriteJobIds.includes(job.id)}
            onFavoriteToggle={onFavoriteToggle}
            onJobClick={onJobClick}
            showScore={showScore}
          />
        ))}
      </div>

      {/* Pagination */}
      {total_pages > 1 && (
        <Pagination
          currentPage={page}
          totalPages={total_pages}
          onPageChange={onPageChange}
        />
      )}
    </div>
  );
}