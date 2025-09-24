'use client';

import { useParams } from 'next/navigation';
import { Metadata } from 'next';
import JobDetail from '@/components/jobs/JobDetail';
import AuthGuard from '@/components/auth/AuthGuard';

interface JobDetailPageProps {
  params: {
    id: string;
  };
}

export default function JobDetailPage({ params }: JobDetailPageProps) {
  const jobId = parseInt(params.id);

  if (isNaN(jobId)) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="max-w-md mx-auto text-center">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">
            無効な求人ID
          </h2>
          <p className="text-gray-600">
            指定された求人IDが正しくありません。
          </p>
        </div>
      </div>
    );
  }

  return (
    <AuthGuard requireAuth={false}>
      <JobDetail jobId={jobId} />
    </AuthGuard>
  );
}