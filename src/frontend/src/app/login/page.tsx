import { Metadata } from 'next';
import Link from 'next/link';
import { BriefcaseIcon } from '@heroicons/react/24/outline';
import LoginForm from '@/components/auth/LoginForm';

export const metadata: Metadata = {
  title: 'ログイン | Job Matching System',
  description: 'アカウントにログインして求人検索を始めましょう',
};

export default function LoginPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col justify-center">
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

        {/* Login Form */}
        <LoginForm />

        {/* Additional Links */}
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
              <Link href="/help" className="font-medium text-primary-600 hover:text-primary-500">
                ログインでお困りの方はこちら
              </Link>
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