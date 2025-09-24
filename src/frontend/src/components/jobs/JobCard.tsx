import Link from 'next/link';
import {
  MapPinIcon,
  ClockIcon,
  CurrencyYenIcon,
  BuildingOfficeIcon
} from '@heroicons/react/24/outline';
import { Job } from '@/types';
import FavoriteButton from '@/components/favorites/FavoriteButton';

interface JobCardProps {
  job: Job;
  onJobClick?: (jobId: number) => void;
  showScore?: boolean;
}

export default function JobCard({
  job,
  onJobClick,
  showScore = false
}: JobCardProps) {
  const handleCardClick = () => {
    onJobClick?.(job.id);
  };

  const formatSalary = (min: number, max: number) => {
    if (min === max || max === 0) {
      return max === 0 ? `${min.toLocaleString()}円〜` : `${min.toLocaleString()}円`;
    }
    return `${min.toLocaleString()}円 〜 ${max.toLocaleString()}円`;
  };

  const getFeatureTags = (featureCodes: string) => {
    if (!featureCodes) return [];

    // Feature codes mapping (simplified for now)
    const featureMap: { [key: string]: string } = {
      '1': '未経験OK',
      '2': '駅近',
      '3': '高時給',
      '4': '週1日〜',
      '5': 'シフト自由',
      '6': '短期',
      '7': '長期',
      '8': '学生歓迎',
      '9': '主婦歓迎',
      '10': '急募',
    };

    return featureCodes
      .split(',')
      .slice(0, 3) // Show max 3 tags
      .map(code => featureMap[code.trim()])
      .filter(Boolean);
  };

  // Use features array if available, otherwise fall back to feature_codes
  const features = job.features && job.features.length > 0
    ? job.features.slice(0, 3).map(f => f.name)
    : getFeatureTags(job.feature_codes || '');

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 hover:shadow-md transition-shadow duration-200">
      <Link href={`/jobs/${job.id}`} onClick={handleCardClick}>
        <div className="p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-4">
            <div className="flex-1 min-w-0">
              <h3 className="text-lg font-semibold text-gray-900 truncate">
                {job.title}
              </h3>
              <div className="flex items-center mt-1 text-sm text-gray-600">
                <BuildingOfficeIcon className="h-4 w-4 mr-1 flex-shrink-0" />
                <span className="truncate">{job.company_name}</span>
              </div>
            </div>

            {/* Favorite Button */}
            <div className="ml-2" onClick={(e) => e.stopPropagation()}>
              <FavoriteButton
                jobId={job.id}
                className="hover:bg-gray-100"
                iconSize="h-5 w-5"
              />
            </div>
          </div>

          {/* Job Details */}
          <div className="space-y-2 mb-4">
            <div className="flex items-center text-sm text-gray-600">
              <CurrencyYenIcon className="h-4 w-4 mr-2 flex-shrink-0" />
              <span className="font-medium text-primary-600">
                {formatSalary(job.min_salary || 0, job.max_salary || 0)}
              </span>
              {(job.employment_type_name || job.employment_type) && (
                <span className="ml-2 text-gray-500">/ {job.employment_type_name || job.employment_type}</span>
              )}
            </div>

            {(job.area || job.company_address || (job.prefecture_name && job.city_name)) && (
              <div className="flex items-center text-sm text-gray-600">
                <MapPinIcon className="h-4 w-4 mr-2 flex-shrink-0" />
                <span className="truncate">
                  {job.area || job.company_address || `${job.prefecture_name} ${job.city_name}`}
                </span>
              </div>
            )}

            {(job.hours || job.working_hours) && (
              <div className="flex items-center text-sm text-gray-600">
                <ClockIcon className="h-4 w-4 mr-2 flex-shrink-0" />
                <span className="truncate">{job.hours || job.working_hours}</span>
              </div>
            )}
          </div>

          {/* Feature Tags */}
          {features.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-4">
              {features.map((feature, index) => (
                <span
                  key={index}
                  className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800"
                >
                  {feature}
                </span>
              ))}
            </div>
          )}

          {/* Welfare/Requirements */}
          {job.welfare && (
            <div className="mb-4">
              <p className="text-sm text-gray-600 line-clamp-2">
                <span className="font-medium">待遇:</span> {job.welfare}
              </p>
            </div>
          )}

          {/* Score (if enabled) */}
          {showScore && (
            <div className="flex items-center justify-between pt-4 border-t border-gray-100">
              <span className="text-sm text-gray-500">マッチ度</span>
              <div className="flex items-center">
                <div className="w-16 bg-gray-200 rounded-full h-2 mr-2">
                  <div
                    className="bg-primary-600 h-2 rounded-full"
                    style={{ width: `${Math.min((job.score || 0) * 10, 100)}%` }}
                  ></div>
                </div>
                <span className="text-sm font-medium text-primary-600">
                  {Math.round((job.score || 0) * 10)}%
                </span>
              </div>
            </div>
          )}

          {/* Action Button */}
          <div className="mt-4 pt-4 border-t border-gray-100">
            <div className="flex items-center justify-between">
              <span className="text-xs text-gray-500">
                {new Date(job.created_at).toLocaleDateString('ja-JP')} 掲載
              </span>
              <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-primary-600 text-white hover:bg-primary-700">
                詳細を見る
              </span>
            </div>
          </div>
        </div>
      </Link>
    </div>
  );
}