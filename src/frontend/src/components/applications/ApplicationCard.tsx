'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  CalendarIcon,
  MapPinIcon,
  BuildingOfficeIcon,
  ClockIcon,
  CurrencyYenIcon,
} from '@heroicons/react/24/outline';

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

interface ApplicationCardProps {
  application: Application;
  onStatusUpdate: (applicationId: number, newStatus: string) => void;
}

const statusColors = {
  pending: 'bg-yellow-100 text-yellow-800',
  reviewing: 'bg-blue-100 text-blue-800',
  interview: 'bg-purple-100 text-purple-800',
  accepted: 'bg-green-100 text-green-800',
  rejected: 'bg-red-100 text-red-800',
  withdrawn: 'bg-gray-100 text-gray-800',
};

const statusLabels = {
  pending: '応募中',
  reviewing: '書類選考中',
  interview: '面接待ち',
  accepted: '採用',
  rejected: '不採用',
  withdrawn: '辞退',
};

export default function ApplicationCard({ application, onStatusUpdate }: ApplicationCardProps) {
  const [isUpdating, setIsUpdating] = useState(false);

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

  const handleStatusChange = async (newStatus: string) => {
    if (isUpdating) return;

    setIsUpdating(true);
    try {
      await onStatusUpdate(application.id, newStatus);
    } finally {
      setIsUpdating(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <div className="flex items-center gap-3 mb-2">
            <h3 className="text-lg font-semibold text-gray-900">
              <Link
                href={`/jobs/${application.job.id}`}
                className="hover:text-primary-600 transition-colors"
              >
                {application.job.title}
              </Link>
            </h3>
            <span
              className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                statusColors[application.status as keyof typeof statusColors] || statusColors.pending
              }`}
            >
              {statusLabels[application.status as keyof typeof statusLabels] || application.status}
            </span>
          </div>

          <div className="flex items-center text-gray-600 mb-3">
            <BuildingOfficeIcon className="h-4 w-4 mr-1" />
            <span className="text-sm">{application.job.company_name}</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-600">
            <div className="flex items-center">
              <MapPinIcon className="h-4 w-4 mr-1" />
              <span>{application.job.prefecture_name} {application.job.city_name}</span>
            </div>
            <div className="flex items-center">
              <ClockIcon className="h-4 w-4 mr-1" />
              <span>{application.job.employment_type_name}</span>
            </div>
            <div className="flex items-center">
              <CurrencyYenIcon className="h-4 w-4 mr-1" />
              <span>{formatWage(application.job.hourly_wage_min, application.job.hourly_wage_max)}</span>
            </div>
          </div>

          <div className="flex items-center text-gray-500 text-sm mt-3">
            <CalendarIcon className="h-4 w-4 mr-1" />
            <span>応募日: {formatDate(application.applied_at)}</span>
          </div>
        </div>

        <div className="ml-6 flex flex-col gap-2">
          <Link
            href={`/jobs/${application.job.id}`}
            className="bg-gray-100 text-gray-700 px-4 py-2 rounded-md text-sm font-medium hover:bg-gray-200 transition-colors text-center"
          >
            求人詳細
          </Link>

          {application.status === 'pending' && (
            <button
              onClick={() => handleStatusChange('withdrawn')}
              disabled={isUpdating}
              className="bg-red-100 text-red-700 px-4 py-2 rounded-md text-sm font-medium hover:bg-red-200 transition-colors disabled:opacity-50"
            >
              {isUpdating ? '処理中...' : '応募辞退'}
            </button>
          )}
        </div>
      </div>

      {application.status === 'interview' && (
        <div className="bg-blue-50 border border-blue-200 rounded-md p-4 mt-4">
          <div className="flex items-center">
            <div className="text-blue-600 text-sm">
              <strong>面接予定</strong>
              <p className="mt-1">
                企業からの連絡をお待ちください。面接の詳細が決まりましたら、登録いただいたメールアドレスにご連絡いたします。
              </p>
            </div>
          </div>
        </div>
      )}

      {application.status === 'accepted' && (
        <div className="bg-green-50 border border-green-200 rounded-md p-4 mt-4">
          <div className="flex items-center">
            <div className="text-green-600 text-sm">
              <strong>おめでとうございます！</strong>
              <p className="mt-1">
                採用が決定いたしました。今後の手続きについては企業から直接ご連絡いたします。
              </p>
            </div>
          </div>
        </div>
      )}

      {application.status === 'rejected' && (
        <div className="bg-gray-50 border border-gray-200 rounded-md p-4 mt-4">
          <div className="flex items-center">
            <div className="text-gray-600 text-sm">
              <strong>選考結果</strong>
              <p className="mt-1">
                今回は残念ながらご縁がございませんでした。他の求人もぜひご検討ください。
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}