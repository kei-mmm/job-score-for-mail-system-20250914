import Link from 'next/link';
import { BriefcaseIcon } from '@heroicons/react/24/outline';

interface FooterProps {
  variant?: 'default' | 'minimal';
}

export default function Footer({ variant = 'default' }: FooterProps) {
  const currentYear = new Date().getFullYear();

  if (variant === 'minimal') {
    return (
      <footer className="bg-gray-50 border-t border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="text-center text-sm text-gray-500">
            <p>&copy; {currentYear} Job Matching System. All rights reserved.</p>
          </div>
        </div>
      </footer>
    );
  }

  return (
    <footer className="bg-gray-900 text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Company Info */}
          <div className="md:col-span-1">
            <div className="flex items-center mb-4">
              <BriefcaseIcon className="h-6 w-6 text-primary-400" />
              <span className="ml-2 text-lg font-bold">Job Matching System</span>
            </div>
            <p className="text-gray-400 text-sm leading-relaxed">
              AIによるパーソナライズされた求人マッチングサービス。
              あなたにぴったりの仕事を見つけるお手伝いをします。
            </p>
            <div className="mt-4 text-sm text-gray-400">
              <p>📧 support@jobmatching.com</p>
              <p>📞 03-1234-5678</p>
              <p>🕒 平日 9:00-18:00</p>
            </div>
          </div>

          {/* Services */}
          <div>
            <h4 className="font-semibold mb-4 text-white">サービス</h4>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/jobs" className="hover:text-white transition-colors">
                  求人検索
                </Link>
              </li>
              <li>
                <Link href="/companies" className="hover:text-white transition-colors">
                  企業一覧
                </Link>
              </li>
              <li>
                <Link href="/areas" className="hover:text-white transition-colors">
                  エリア別求人
                </Link>
              </li>
              <li>
                <Link href="/features" className="hover:text-white transition-colors">
                  特集・まとめ
                </Link>
              </li>
              <li>
                <Link href="/recommend" className="hover:text-white transition-colors">
                  おすすめ求人
                </Link>
              </li>
            </ul>
          </div>

          {/* Support */}
          <div>
            <h4 className="font-semibold mb-4 text-white">サポート</h4>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/help" className="hover:text-white transition-colors">
                  ヘルプ
                </Link>
              </li>
              <li>
                <Link href="/guide" className="hover:text-white transition-colors">
                  利用ガイド
                </Link>
              </li>
              <li>
                <Link href="/faq" className="hover:text-white transition-colors">
                  よくある質問
                </Link>
              </li>
              <li>
                <Link href="/contact" className="hover:text-white transition-colors">
                  お問い合わせ
                </Link>
              </li>
              <li>
                <Link href="/feedback" className="hover:text-white transition-colors">
                  ご意見・ご要望
                </Link>
              </li>
            </ul>
          </div>

          {/* Company */}
          <div>
            <h4 className="font-semibold mb-4 text-white">企業情報</h4>
            <ul className="space-y-2 text-sm text-gray-400">
              <li>
                <Link href="/about" className="hover:text-white transition-colors">
                  会社概要
                </Link>
              </li>
              <li>
                <Link href="/news" className="hover:text-white transition-colors">
                  お知らせ
                </Link>
              </li>
              <li>
                <Link href="/careers" className="hover:text-white transition-colors">
                  採用情報
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="hover:text-white transition-colors">
                  プライバシーポリシー
                </Link>
              </li>
              <li>
                <Link href="/terms" className="hover:text-white transition-colors">
                  利用規約
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Social Links & Additional Info */}
        <div className="mt-8 pt-8 border-t border-gray-800">
          <div className="flex flex-col md:flex-row justify-between items-center">
            <div className="flex flex-col md:flex-row items-center space-y-2 md:space-y-0 md:space-x-6 text-sm text-gray-400">
              <Link href="/sitemap" className="hover:text-white transition-colors">
                サイトマップ
              </Link>
              <Link href="/accessibility" className="hover:text-white transition-colors">
                アクセシビリティ
              </Link>
              <Link href="/security" className="hover:text-white transition-colors">
                セキュリティ
              </Link>
              <span className="text-gray-500">|</span>
              <span>求人数: 10,000件以上</span>
              <span className="text-gray-500">|</span>
              <span>登録企業数: 1,000社以上</span>
            </div>

            {/* Social Media Icons */}
            <div className="flex space-x-4 mt-4 md:mt-0">
              <a
                href="#"
                className="text-gray-400 hover:text-white transition-colors"
                aria-label="Twitter"
              >
                <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M6.29 18.251c7.547 0 11.675-6.253 11.675-11.675 0-.178 0-.355-.012-.53A8.348 8.348 0 0020 3.92a8.19 8.19 0 01-2.357.646 4.118 4.118 0 001.804-2.27 8.224 8.224 0 01-2.605.996 4.107 4.107 0 00-6.993 3.743 11.65 11.65 0 01-8.457-4.287 4.106 4.106 0 001.27 5.477A4.073 4.073 0 01.8 7.713v.052a4.105 4.105 0 003.292 4.022 4.095 4.095 0 01-1.853.07 4.108 4.108 0 003.834 2.85A8.233 8.233 0 010 16.407a11.616 11.616 0 006.29 1.84" />
                </svg>
              </a>
              <a
                href="#"
                className="text-gray-400 hover:text-white transition-colors"
                aria-label="Facebook"
              >
                <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M20 10C20 4.477 15.523 0 10 0S0 4.477 0 10c0 4.991 3.657 9.128 8.438 9.878v-6.987h-2.54V10h2.54V7.797c0-2.506 1.492-3.89 3.777-3.89 1.094 0 2.238.195 2.238.195v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562V10h2.773l-.443 2.89h-2.33v6.988C16.343 19.128 20 14.991 20 10z"
                    clipRule="evenodd"
                  />
                </svg>
              </a>
              <a
                href="#"
                className="text-gray-400 hover:text-white transition-colors"
                aria-label="LINE"
              >
                <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 0C5.373 0 0 4.975 0 11.111c0 3.497 1.745 6.616 4.472 8.652L4.038 24l4.741-2.638C9.986 21.785 11.956 22 12 22c6.627 0 12-4.975 12-11.111S18.627 0 12 0z" />
                </svg>
              </a>
            </div>
          </div>

          <div className="mt-4 text-center text-sm text-gray-500">
            <p>&copy; {currentYear} Job Matching System. All rights reserved.</p>
            <p className="mt-1">
              当サイトは、求職者と企業をつなぐマッチングプラットフォームです。
              厚生労働省の職業紹介事業許可を取得しています。
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}