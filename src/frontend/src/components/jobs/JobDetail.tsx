'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
  MapPinIcon,
  CurrencyYenIcon,
  ClockIcon,
  CalendarDaysIcon,
  UserGroupIcon,
  HeartIcon,
  ShareIcon,
  BuildingOfficeIcon,
  PhoneIcon,
  EnvelopeIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  ArrowLeftIcon
} from '@heroicons/react/24/outline';
import { HeartIcon as HeartIconSolid } from '@heroicons/react/24/solid';
import { Job, JobApplication } from '@/types';
import { apiClient } from '@/lib/api';
import { useAuth } from '@/hooks/useAuth';
import Button from '@/components/common/Button';
import Modal from '@/components/common/Modal';
import FavoriteButton from '@/components/favorites/FavoriteButton';

interface JobDetailProps {
  jobId: number;
  initialJob?: Job;
}

export default function JobDetail({ jobId, initialJob }: JobDetailProps) {
  const router = useRouter();
  const { isAuthenticated } = useAuth();
  const [job, setJob] = useState<Job | null>(initialJob || null);
  const [isLoading, setIsLoading] = useState(!initialJob);
  const [isApplying, setIsApplying] = useState(false);
  const [showApplicationModal, setShowApplicationModal] = useState(false);
  const [applicationMessage, setApplicationMessage] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!initialJob) {
      loadJobDetail();
    }

    // Track job view
    apiClient.trackUserAction(jobId, 'view', 'detail');
  }, [jobId, initialJob]);

  const loadJobDetail = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await apiClient.getJob(jobId);
      if (response.success && response.data) {
        setJob(response.data);
        // For now, set favorite to false since we don't have the favorite status in the response
        setIsFavorite(false);
      } else {
        setError('求人情報の読み込みに失敗しました');
      }
    } catch (error) {
      console.error('Job detail load error:', error);
      setError('求人情報の読み込み中にエラーが発生しました');
    } finally {
      setIsLoading(false);
    }
  };


  const handleShare = async () => {
    try {
      await navigator.share({
        title: job?.title || '求人情報',
        text: `${job?.company_name}の求人をチェック！`,
        url: window.location.href,
      });
      apiClient.trackUserAction(jobId, 'share', 'detail');
    } catch (error) {
      // Fallback to clipboard
      navigator.clipboard.writeText(window.location.href);
    }
  };

  const handleApply = () => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    setShowApplicationModal(true);
    apiClient.trackUserAction(jobId, 'apply_start', 'detail');
  };

  const submitApplication = async () => {
    if (!applicationMessage.trim()) {
      return;
    }

    setIsApplying(true);
    try {
      const response = await apiClient.applyToJob(jobId);
      if (response.success) {
        setShowApplicationModal(false);
        setApplicationMessage('');
        apiClient.trackUserAction(jobId, 'apply_complete', 'detail');

        // Show success notification
        alert('応募が完了しました！企業からの連絡をお待ちください。');
      } else {
        alert(response.error?.detail || '応募中にエラーが発生しました。');
      }
    } catch (error) {
      console.error('Application error:', error);
      alert('応募中にエラーが発生しました。');
    } finally {
      setIsApplying(false);
    }
  };

  const formatSalary = (job: Job) => {
    const parts = [];
    if (job.hourly_wage_min && job.hourly_wage_max) {
      parts.push(`時給 ${job.hourly_wage_min.toLocaleString()}〜${job.hourly_wage_max.toLocaleString()}円`);
    } else if (job.hourly_wage_min) {
      parts.push(`時給 ${job.hourly_wage_min.toLocaleString()}円〜`);
    }

    if (job.monthly_salary_min && job.monthly_salary_max) {
      parts.push(`月給 ${job.monthly_salary_min.toLocaleString()}〜${job.monthly_salary_max.toLocaleString()}円`);
    } else if (job.monthly_salary_min) {
      parts.push(`月給 ${job.monthly_salary_min.toLocaleString()}円〜`);
    }

    return parts.join(' / ') || '応相談';
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="animate-pulse">
            <div className="bg-white rounded-lg shadow-sm p-6 mb-6">
              <div className="h-8 bg-gray-300 rounded mb-4"></div>
              <div className="h-4 bg-gray-300 rounded mb-2"></div>
              <div className="h-4 bg-gray-300 rounded w-2/3"></div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="max-w-md mx-auto text-center">
          <ExclamationTriangleIcon className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">
            求人情報が見つかりません
          </h2>
          <p className="text-gray-600 mb-6">
            {error || '指定された求人は存在しないか、削除された可能性があります。'}
          </p>
          <Button
            onClick={() => router.push('/jobs')}
            variant="primary"
          >
            求人一覧に戻る
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back Button */}
        <div className="mb-6">
          <button
            onClick={() => router.back()}
            className="flex items-center text-gray-600 hover:text-gray-900 transition-colors"
          >
            <ArrowLeftIcon className="h-5 w-5 mr-2" />
            戻る
          </button>
        </div>

        {/* Job Header */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
          <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between">
            <div className="flex-1">
              <h1 className="text-2xl font-bold text-gray-900 mb-2">
                {job.title}
              </h1>
              <div className="flex items-center text-lg text-gray-700 mb-4">
                <BuildingOfficeIcon className="h-5 w-5 mr-2" />
                {job.company_name}
              </div>

              {/* Key Info */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
                <div className="flex items-center text-gray-600">
                  <MapPinIcon className="h-5 w-5 mr-2 text-gray-400" />
                  {job.prefecture_name} {job.city_name}
                </div>
                <div className="flex items-center text-gray-600">
                  <CurrencyYenIcon className="h-5 w-5 mr-2 text-gray-400" />
                  {formatSalary(job)}
                </div>
                <div className="flex items-center text-gray-600">
                  <ClockIcon className="h-5 w-5 mr-2 text-gray-400" />
                  {job.working_hours || '応相談'}
                </div>
                <div className="flex items-center text-gray-600">
                  <CalendarDaysIcon className="h-5 w-5 mr-2 text-gray-400" />
                  {job.employment_type_name}
                </div>
              </div>

              {/* Features */}
              {job.features && job.features.length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {job.features.map((feature) => (
                    <span
                      key={feature.id}
                      className="inline-flex items-center px-3 py-1 text-xs font-medium bg-blue-100 text-blue-800 rounded-full"
                    >
                      {feature.name}
                    </span>
                  ))}
                </div>
              )}
            </div>

            {/* Action Buttons */}
            <div className="flex items-center space-x-3 mt-6 lg:mt-0 lg:ml-6">
              <FavoriteButton
                jobId={jobId}
                className="border border-gray-300 bg-white"
                iconSize="h-6 w-6"
              />
              <button
                onClick={handleShare}
                className="p-2 rounded-full border border-gray-300 bg-white text-gray-400 hover:text-gray-600 transition-colors"
              >
                <ShareIcon className="h-6 w-6" />
              </button>
              <Button
                onClick={handleApply}
                variant="primary"
                size="lg"
                className="px-8"
              >
                応募する
              </Button>
            </div>
          </div>
        </div>

        {/* Job Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Job Description */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                仕事内容
              </h2>
              <div className="prose prose-sm max-w-none text-gray-700">
                {job.description ? (
                  <div dangerouslySetInnerHTML={{ __html: job.description.replace(/\n/g, '<br>') }} />
                ) : (
                  <p>詳細については直接お問い合わせください。</p>
                )}
              </div>
            </div>

            {/* Requirements */}
            {job.requirements && (
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  応募資格・条件
                </h2>
                <div className="prose prose-sm max-w-none text-gray-700">
                  <div dangerouslySetInnerHTML={{ __html: job.requirements.replace(/\n/g, '<br>') }} />
                </div>
              </div>
            )}

            {/* Benefits */}
            {job.benefits && (
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4">
                  待遇・福利厚生
                </h2>
                <div className="prose prose-sm max-w-none text-gray-700">
                  <div dangerouslySetInnerHTML={{ __html: job.benefits.replace(/\n/g, '<br>') }} />
                </div>
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Company Info */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                企業情報
              </h3>
              <div className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">会社名</dt>
                  <dd className="text-sm text-gray-900">{job.company_name}</dd>
                </div>
                {job.company_address && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500">所在地</dt>
                    <dd className="text-sm text-gray-900">{job.company_address}</dd>
                  </div>
                )}
                {job.company_phone && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500">電話番号</dt>
                    <dd className="text-sm text-gray-900 flex items-center">
                      <PhoneIcon className="h-4 w-4 mr-1" />
                      {job.company_phone}
                    </dd>
                  </div>
                )}
                {job.company_email && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500">メール</dt>
                    <dd className="text-sm text-gray-900 flex items-center">
                      <EnvelopeIcon className="h-4 w-4 mr-1" />
                      {job.company_email}
                    </dd>
                  </div>
                )}
              </div>
            </div>

            {/* Job Details */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                勤務詳細
              </h3>
              <div className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">勤務地</dt>
                  <dd className="text-sm text-gray-900">
                    {job.work_location || `${job.prefecture_name} ${job.city_name}`}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">勤務時間</dt>
                  <dd className="text-sm text-gray-900">
                    {job.working_hours || '応相談'}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">雇用形態</dt>
                  <dd className="text-sm text-gray-900">{job.employment_type_name}</dd>
                </div>
                {job.application_deadline && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500">応募締切</dt>
                    <dd className="text-sm text-gray-900">
                      {new Date(job.application_deadline).toLocaleDateString('ja-JP')}
                    </dd>
                  </div>
                )}
              </div>
            </div>

            {/* Application Notice */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-start">
                <CheckCircleIcon className="h-5 w-5 text-blue-600 mt-0.5 mr-3 flex-shrink-0" />
                <div className="text-sm text-blue-800">
                  <p className="font-medium mb-1">応募について</p>
                  <p>
                    応募後、企業から直接連絡が届きます。
                    面接日程や詳細についてはメールまたは電話でご案内いたします。
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Application Modal */}
      <Modal
        isOpen={showApplicationModal}
        onClose={() => setShowApplicationModal(false)}
        title="応募申し込み"
      >
        <div className="space-y-4">
          <div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              {job.title}
            </h3>
            <p className="text-sm text-gray-600">
              {job.company_name}
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              志望動機・自己PR
            </label>
            <textarea
              value={applicationMessage}
              onChange={(e) => setApplicationMessage(e.target.value)}
              rows={6}
              className="w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              placeholder="この仕事に応募する理由や、あなたの経験・スキルについて簡潔に記載してください..."
              required
            />
          </div>

          <div className="bg-yellow-50 border border-yellow-200 rounded-md p-3">
            <p className="text-sm text-yellow-800">
              応募内容は企業に直接送信されます。
              送信後の修正はできませんのでご注意ください。
            </p>
          </div>

          <div className="flex space-x-3 pt-4">
            <Button
              onClick={() => setShowApplicationModal(false)}
              variant="secondary"
              className="flex-1"
            >
              キャンセル
            </Button>
            <Button
              onClick={submitApplication}
              variant="primary"
              className="flex-1"
              disabled={isApplying || !applicationMessage.trim()}
              loading={isApplying}
            >
              応募する
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}