'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { SearchFilters as SearchFiltersType, SearchResults } from '@/types';
import { apiClient } from '@/lib/api';
import SearchFilters from '@/components/jobs/SearchFilters';
import JobList from '@/components/jobs/JobList';
import AuthGuard from '@/components/auth/AuthGuard';

export default function JobsPage() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [filters, setFilters] = useState<SearchFiltersType>({});
  const [searchResults, setSearchResults] = useState<SearchResults>({
    jobs: [],
    total: 0,
    page: 1,
    per_page: 20,
    total_pages: 1,
  });
  const [isLoading, setIsLoading] = useState(false);
  const [favoriteJobIds, setFavoriteJobIds] = useState<number[]>([]);

  // Initialize filters from URL params
  useEffect(() => {
    const urlFilters: SearchFiltersType = {};

    if (searchParams) {
      const keyword = searchParams.get('keyword');
      const prefecture = searchParams.get('prefecture');
      const city = searchParams.get('city');
      const employment_type = searchParams.get('employment_type');
      const min_salary = searchParams.get('min_salary');
      const max_salary = searchParams.get('max_salary');
      const features = searchParams.get('features');

      if (keyword) urlFilters.keyword = keyword;
      if (prefecture) urlFilters.prefecture = Number(prefecture);
      if (city) urlFilters.city = Number(city);
      if (employment_type) urlFilters.employment_type = Number(employment_type);
      if (min_salary) urlFilters.min_salary = Number(min_salary);
      if (max_salary) urlFilters.max_salary = Number(max_salary);
      if (features) urlFilters.features = features.split(',').map(Number);
    }

    setFilters(urlFilters);

    // Perform initial search if there are any filters
    if (Object.keys(urlFilters).length > 0) {
      searchJobs(urlFilters, 1);
    } else {
      // Load all jobs if no filters
      searchJobs({}, 1);
    }
  }, [searchParams]);

  const searchJobs = useCallback(async (searchFilters: SearchFiltersType, page: number = 1) => {
    setIsLoading(true);
    try {
      const response = await apiClient.searchJobs({
        ...searchFilters,
        page,
        per_page: 20,
      });

      if (response.success && response.data) {
        setSearchResults(response.data);
      } else {
        console.error('Search failed:', response.error);
        setSearchResults({
          jobs: [],
          total: 0,
          page: 1,
          per_page: 20,
          total_pages: 1,
        });
      }
    } catch (error) {
      console.error('Search error:', error);
      setSearchResults({
        jobs: [],
        total: 0,
        page: 1,
        per_page: 20,
        total_pages: 1,
      });
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleFiltersChange = (newFilters: SearchFiltersType) => {
    setFilters(newFilters);

    // Update URL params
    const params = new URLSearchParams();
    Object.entries(newFilters).forEach(([key, value]) => {
      if (value !== undefined && value !== '' && value !== null) {
        if (Array.isArray(value)) {
          if (value.length > 0) {
            params.set(key, value.join(','));
          }
        } else {
          params.set(key, String(value));
        }
      }
    });

    const newUrl = params.toString() ? `/jobs?${params.toString()}` : '/jobs';
    router.replace(newUrl);
  };

  const handleSearch = () => {
    searchJobs(filters, 1);
  };

  const handlePageChange = (page: number) => {
    searchJobs(filters, page);
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleJobClick = (jobId: number) => {
    // Track job view action
    apiClient.trackUserAction(jobId, 'open', 'search');
    router.push(`/jobs/${jobId}`);
  };

  const handleFavoriteToggle = (jobId: number, isFavorite: boolean) => {
    if (isFavorite) {
      setFavoriteJobIds(prev => [...prev, jobId]);
    } else {
      setFavoriteJobIds(prev => prev.filter(id => id !== jobId));
    }

    // Here you would typically call an API to save the favorite status
    // For now, we'll just store it in local state
  };

  return (
    <AuthGuard requireAuth={false}>
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Page Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">求人検索</h1>
            <p className="text-gray-600">
              あなたにぴったりの求人を見つけましょう
            </p>
          </div>

          {/* Search Filters */}
          <div className="mb-8">
            <SearchFilters
              filters={filters}
              onFiltersChange={handleFiltersChange}
              onSearch={handleSearch}
              isLoading={isLoading}
            />
          </div>

          {/* Search Results */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Main Content */}
            <div className="lg:col-span-4">
              <JobList
                searchResults={searchResults}
                onPageChange={handlePageChange}
                onJobClick={handleJobClick}
                onFavoriteToggle={handleFavoriteToggle}
                favoriteJobIds={favoriteJobIds}
                showScore={true}
                isLoading={isLoading}
              />
            </div>
          </div>

          {/* Search Tips */}
          {!isLoading && searchResults.jobs.length === 0 && Object.keys(filters).length === 0 && (
            <div className="mt-12 bg-white rounded-lg shadow-sm border border-gray-200 p-8">
              <h3 className="text-lg font-medium text-gray-900 mb-4">
                検索のコツ
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <h4 className="font-medium text-gray-900 mb-2">キーワード検索</h4>
                  <ul className="text-sm text-gray-600 space-y-1">
                    <li>• 職種名で検索（例：コンビニ、カフェ、事務）</li>
                    <li>• 会社名で検索（例：セブンイレブン、スタバ）</li>
                    <li>• 複数のキーワードをスペースで区切る</li>
                  </ul>
                </div>
                <div>
                  <h4 className="font-medium text-gray-900 mb-2">条件を絞り込む</h4>
                  <ul className="text-sm text-gray-600 space-y-1">
                    <li>• 勤務地を指定して通いやすい求人を探す</li>
                    <li>• 希望時給を設定して条件に合う求人をチェック</li>
                    <li>• こだわり条件で理想の働き方を見つける</li>
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </AuthGuard>
  );
}