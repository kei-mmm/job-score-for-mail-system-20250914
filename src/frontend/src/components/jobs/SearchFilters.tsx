'use client';

import { useState, useEffect } from 'react';
import {
  MagnifyingGlassIcon,
  FunnelIcon,
  XMarkIcon
} from '@heroicons/react/24/outline';
import { SearchFilters as SearchFiltersType } from '@/types';
import { apiClient } from '@/lib/api';

interface SearchFiltersProps {
  filters: SearchFiltersType;
  onFiltersChange: (filters: SearchFiltersType) => void;
  onSearch: () => void;
  isLoading?: boolean;
}

export default function SearchFilters({
  filters,
  onFiltersChange,
  onSearch,
  isLoading = false
}: SearchFiltersProps) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [masterData, setMasterData] = useState<{
    prefectures: any[];
    cities: any[];
    employmentTypes: any[];
  }>({
    prefectures: [],
    cities: [],
    employmentTypes: [],
  });

  useEffect(() => {
    loadMasterData();
  }, []);

  useEffect(() => {
    if (filters.prefecture) {
      loadCities(filters.prefecture);
    }
  }, [filters.prefecture]);

  const loadMasterData = async () => {
    try {
      const [prefecturesRes, employmentTypesRes] = await Promise.all([
        apiClient.getPrefectures(),
        apiClient.getEmploymentTypes(),
      ]);

      setMasterData(prev => ({
        ...prev,
        prefectures: prefecturesRes.success ? prefecturesRes.data || [] : [],
        employmentTypes: employmentTypesRes.success ? employmentTypesRes.data || [] : [],
      }));
    } catch (error) {
      console.error('Failed to load master data:', error);
    }
  };

  const loadCities = async (prefectureId: number) => {
    try {
      const response = await apiClient.getCities(prefectureId);
      setMasterData(prev => ({
        ...prev,
        cities: response.success ? response.data || [] : [],
      }));
    } catch (error) {
      console.error('Failed to load cities:', error);
    }
  };

  const handleInputChange = (field: keyof SearchFiltersType, value: any) => {
    const newFilters = { ...filters, [field]: value };

    // Clear city when prefecture changes
    if (field === 'prefecture') {
      newFilters.city = undefined;
    }

    onFiltersChange(newFilters);
  };

  const handleKeywordSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch();
  };

  const clearFilters = () => {
    onFiltersChange({});
  };

  const hasActiveFilters = Object.values(filters).some(value =>
    value !== undefined && value !== '' && (Array.isArray(value) ? value.length > 0 : true)
  );

  return (
    <div className="bg-white shadow-sm border border-gray-200 rounded-lg">
      {/* Main Search */}
      <div className="p-4">
        <form onSubmit={handleKeywordSubmit} className="flex gap-2">
          <div className="flex-1 relative">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              placeholder="キーワードで検索"
              value={filters.keyword || ''}
              onChange={(e) => handleInputChange('keyword', e.target.value)}
              className="w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            />
          </div>
          <button
            type="button"
            onClick={() => setIsExpanded(!isExpanded)}
            className={`px-4 py-2 border rounded-md flex items-center gap-2 transition-colors ${
              isExpanded || hasActiveFilters
                ? 'border-primary-600 text-primary-600 bg-primary-50'
                : 'border-gray-300 text-gray-700 hover:bg-gray-50'
            }`}
          >
            <FunnelIcon className="h-4 w-4" />
            <span className="hidden sm:inline">詳細検索</span>
            {hasActiveFilters && (
              <span className="ml-1 px-2 py-0.5 bg-primary-600 text-white text-xs rounded-full">
                ON
              </span>
            )}
          </button>
          <button
            type="submit"
            disabled={isLoading}
            className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <div className="flex items-center">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                検索中
              </div>
            ) : (
              '検索'
            )}
          </button>
        </form>
      </div>

      {/* Expanded Filters */}
      {isExpanded && (
        <div className="border-t border-gray-200 p-4">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {/* Prefecture */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                都道府県
              </label>
              <select
                value={filters.prefecture || ''}
                onChange={(e) => handleInputChange('prefecture', e.target.value ? Number(e.target.value) : undefined)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">すべて</option>
                {masterData.prefectures.map((pref: any) => (
                  <option key={pref.pref_cd} value={pref.pref_cd}>
                    {pref.name}
                  </option>
                ))}
              </select>
            </div>

            {/* City */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                市区町村
              </label>
              <select
                value={filters.city || ''}
                onChange={(e) => handleInputChange('city', e.target.value ? Number(e.target.value) : undefined)}
                disabled={!filters.prefecture}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500 disabled:bg-gray-100"
              >
                <option value="">すべて</option>
                {masterData.cities.map((city: any) => (
                  <option key={city.city_cd} value={city.city_cd}>
                    {city.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Employment Type */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                雇用形態
              </label>
              <select
                value={filters.employment_type || ''}
                onChange={(e) => handleInputChange('employment_type', e.target.value ? Number(e.target.value) : undefined)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">すべて</option>
                {masterData.employmentTypes.map((type: any) => (
                  <option key={type.employment_type_cd} value={type.employment_type_cd}>
                    {type.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Salary Range */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                最低時給
              </label>
              <select
                value={filters.min_salary || ''}
                onChange={(e) => handleInputChange('min_salary', e.target.value ? Number(e.target.value) : undefined)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">指定なし</option>
                <option value="900">900円以上</option>
                <option value="1000">1,000円以上</option>
                <option value="1100">1,100円以上</option>
                <option value="1200">1,200円以上</option>
                <option value="1300">1,300円以上</option>
                <option value="1400">1,400円以上</option>
                <option value="1500">1,500円以上</option>
                <option value="1600">1,600円以上</option>
                <option value="1700">1,700円以上</option>
                <option value="2000">2,000円以上</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                最高時給
              </label>
              <select
                value={filters.max_salary || ''}
                onChange={(e) => handleInputChange('max_salary', e.target.value ? Number(e.target.value) : undefined)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              >
                <option value="">指定なし</option>
                <option value="1000">1,000円以下</option>
                <option value="1200">1,200円以下</option>
                <option value="1400">1,400円以下</option>
                <option value="1600">1,600円以下</option>
                <option value="1800">1,800円以下</option>
                <option value="2000">2,000円以下</option>
                <option value="2500">2,500円以下</option>
                <option value="3000">3,000円以下</option>
              </select>
            </div>

            {/* Features */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                こだわり条件
              </label>
              <div className="space-y-2">
                {[
                  { value: 1, label: '未経験OK' },
                  { value: 2, label: '駅近' },
                  { value: 3, label: '高時給' },
                  { value: 4, label: '週1日〜' },
                  { value: 5, label: 'シフト自由' },
                ].map((feature) => (
                  <label key={feature.value} className="flex items-center">
                    <input
                      type="checkbox"
                      checked={filters.features?.includes(feature.value) || false}
                      onChange={(e) => {
                        const currentFeatures = filters.features || [];
                        const newFeatures = e.target.checked
                          ? [...currentFeatures, feature.value]
                          : currentFeatures.filter(f => f !== feature.value);
                        handleInputChange('features', newFeatures.length > 0 ? newFeatures : undefined);
                      }}
                      className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                    />
                    <span className="ml-2 text-sm text-gray-700">{feature.label}</span>
                  </label>
                ))}
              </div>
            </div>
          </div>

          {/* Filter Actions */}
          {hasActiveFilters && (
            <div className="mt-4 pt-4 border-t border-gray-200 flex justify-between">
              <button
                type="button"
                onClick={clearFilters}
                className="flex items-center text-sm text-gray-600 hover:text-gray-800"
              >
                <XMarkIcon className="h-4 w-4 mr-1" />
                条件をクリア
              </button>
              <button
                type="button"
                onClick={onSearch}
                className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 text-sm"
              >
                この条件で検索
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}