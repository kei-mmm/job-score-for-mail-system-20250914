'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  UserIcon,
  HeartIcon,
  DocumentTextIcon,
  Cog6ToothIcon
} from '@heroicons/react/24/outline';
import AuthGuard from '@/components/auth/AuthGuard';
import ProfileForm from '@/components/profile/ProfileForm';
import { UserProfile } from '@/types';

type TabType = 'profile' | 'favorites' | 'applications' | 'settings';

export default function ProfilePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<TabType>('profile');

  const tabs = [
    {
      id: 'profile' as TabType,
      name: 'プロフィール',
      icon: UserIcon,
      description: '基本情報と希望条件の設定'
    },
    {
      id: 'favorites' as TabType,
      name: 'お気に入り',
      icon: HeartIcon,
      description: 'お気に入りに登録した求人'
    },
    {
      id: 'applications' as TabType,
      name: '応募履歴',
      icon: DocumentTextIcon,
      description: '応募した求人の履歴'
    },
    {
      id: 'settings' as TabType,
      name: '設定',
      icon: Cog6ToothIcon,
      description: 'アカウント設定'
    }
  ];

  const handleProfileSave = (profile: UserProfile) => {
    // Handle profile save success
    console.log('Profile saved:', profile);
  };

  const renderTabContent = () => {
    switch (activeTab) {
      case 'profile':
        return <ProfileForm onSave={handleProfileSave} />;
      case 'favorites':
        return (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              お気に入り求人
            </h3>
            <div className="text-center text-gray-500 py-12">
              <HeartIcon className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p>お気に入りに登録した求人はありません</p>
              <button
                onClick={() => router.push('/jobs')}
                className="mt-4 text-primary-600 hover:text-primary-700 font-medium"
              >
                求人を探す
              </button>
            </div>
          </div>
        );
      case 'applications':
        return (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              応募履歴
            </h3>
            <div className="text-center text-gray-500 py-12">
              <DocumentTextIcon className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p>応募した求人はありません</p>
              <button
                onClick={() => router.push('/jobs')}
                className="mt-4 text-primary-600 hover:text-primary-700 font-medium"
              >
                求人を探す
              </button>
            </div>
          </div>
        );
      case 'settings':
        return (
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              アカウント設定
            </h3>
            <div className="space-y-6">
              <div className="border-b border-gray-200 pb-6">
                <h4 className="text-base font-medium text-gray-900 mb-2">
                  メール通知設定
                </h4>
                <div className="space-y-3">
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      defaultChecked
                      className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      新着求人の通知を受け取る
                    </span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      defaultChecked
                      className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      応募結果の通知を受け取る
                    </span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      おすすめ求人の通知を受け取る
                    </span>
                  </label>
                </div>
              </div>

              <div className="border-b border-gray-200 pb-6">
                <h4 className="text-base font-medium text-gray-900 mb-2">
                  プライバシー設定
                </h4>
                <div className="space-y-3">
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      defaultChecked
                      className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      プロフィールを企業に公開する
                    </span>
                  </label>
                  <label className="flex items-center">
                    <input
                      type="checkbox"
                      className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    <span className="ml-3 text-sm text-gray-700">
                      スカウトメールを受け取る
                    </span>
                  </label>
                </div>
              </div>

              <div>
                <h4 className="text-base font-medium text-gray-900 mb-4">
                  アカウント管理
                </h4>
                <div className="space-y-3">
                  <button className="text-primary-600 hover:text-primary-700 font-medium text-sm">
                    パスワードを変更
                  </button>
                  <br />
                  <button className="text-red-600 hover:text-red-700 font-medium text-sm">
                    アカウントを削除
                  </button>
                </div>
              </div>
            </div>
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <AuthGuard requireAuth={true}>
      <div className="min-h-screen bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {/* Page Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              マイページ
            </h1>
            <p className="text-gray-600">
              プロフィールや応募履歴を管理できます
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            {/* Sidebar */}
            <div className="lg:col-span-1">
              <nav className="space-y-1">
                {tabs.map((tab) => {
                  const Icon = tab.icon;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`w-full flex items-center px-4 py-3 text-sm font-medium rounded-lg transition-colors ${
                        activeTab === tab.id
                          ? 'bg-primary-100 text-primary-700 border-primary-200'
                          : 'text-gray-700 hover:bg-gray-100'
                      }`}
                    >
                      <Icon className="h-5 w-5 mr-3" />
                      <div className="text-left">
                        <div className="font-medium">{tab.name}</div>
                        <div className="text-xs text-gray-500 mt-1">
                          {tab.description}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </nav>

              {/* Quick Actions */}
              <div className="mt-8 bg-white rounded-lg shadow-sm border border-gray-200 p-4">
                <h3 className="text-sm font-medium text-gray-900 mb-3">
                  クイックアクション
                </h3>
                <div className="space-y-2">
                  <button
                    onClick={() => router.push('/jobs')}
                    className="w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-md transition-colors"
                  >
                    求人を探す
                  </button>
                  <button
                    onClick={() => router.push('/jobs?recommend=true')}
                    className="w-full text-left px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-md transition-colors"
                  >
                    おすすめ求人を見る
                  </button>
                </div>
              </div>
            </div>

            {/* Main Content */}
            <div className="lg:col-span-3">
              {renderTabContent()}
            </div>
          </div>
        </div>
      </div>
    </AuthGuard>
  );
}