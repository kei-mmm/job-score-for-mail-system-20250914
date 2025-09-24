import { Metadata } from 'next';
import Link from 'next/link';
import { BriefcaseIcon } from '@heroicons/react/24/outline';
import RegisterForm from '@/components/auth/RegisterForm';

export const metadata: Metadata = {
  title: '新規登録 | Job Matching System',
  description: 'アカウントを作成してパーソナライズされた求人情報を受け取りましょう',
};

export default function RegisterPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center">
            <BriefcaseIcon className="h-8 w-8 text-primary-600" />
            <span className="ml-2 text-xl font-bold text-gray-900">
              Job Matching System
            </span>
          </Link>
        </div>

        {/* Registration Benefits */}
        <div className="bg-white shadow-sm rounded-lg p-6 mb-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            登録すると利用できる機能
          </h3>
          <ul className="space-y-2 text-sm text-gray-600">
            <li className="flex items-center">
              <div className="w-2 h-2 bg-primary-600 rounded-full mr-3"></div>
              AIによるパーソナライズされた求人推薦
            </li>
            <li className="flex items-center">
              <div className="w-2 h-2 bg-primary-600 rounded-full mr-3"></div>
              応募履歴の管理
            </li>
            <li className="flex items-center">
              <div className="w-2 h-2 bg-primary-600 rounded-full mr-3"></div>
              お気に入り求人の保存
            </li>
            <li className="flex items-center">
              <div className="w-2 h-2 bg-primary-600 rounded-full mr-3"></div>
              新着求人の通知
            </li>
          </ul>
        </div>

        {/* Register Form */}
        <RegisterForm />

        {/* Additional Information */}
        <div className="mt-8 text-center">
          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-300" />
            </div>
            <div className="relative flex justify-center text-sm">
              <span className="px-2 bg-gray-50 text-gray-500">または</span>
            </div>
          </div>

          <div className="mt-6 space-y-4">
            <Link
              href="/"
              className="w-full flex justify-center py-2 px-4 border border-gray-300 rounded-md shadow-sm bg-white text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              ホームに戻る
            </Link>

            <div className="text-sm text-gray-600">
              <p>登録は無料です。いつでも退会できます。</p>
            </div>
          </div>
        </div>
      </div>

      {/* Security Note */}
      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg className="h-5 w-5 text-blue-400" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
              </svg>
            </div>
            <div className="ml-3">
              <p className="text-sm text-blue-700">
                <strong>セキュリティについて:</strong> お客様の個人情報は暗号化されて保護されます。
                詳細は
                <Link href="/privacy" className="font-medium underline">
                  プライバシーポリシー
                </Link>
                をご確認ください。
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="mt-8 text-center text-xs text-gray-500">
        <p>&copy; 2024 Job Matching System. All rights reserved.</p>
        <div className="mt-2 space-x-4">
          <Link href="/terms" className="hover:text-gray-700">利用規約</Link>
          <Link href="/privacy" className="hover:text-gray-700">プライバシーポリシー</Link>
          <Link href="/contact" className="hover:text-gray-700">お問い合わせ</Link>
        </div>
      </footer>
    </div>
  );
}