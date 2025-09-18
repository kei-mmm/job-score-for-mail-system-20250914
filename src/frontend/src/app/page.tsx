import { Metadata } from 'next';
import Link from 'next/link';
import {
  MagnifyingGlassIcon,
  UserIcon,
  BriefcaseIcon,
  StarIcon
} from '@heroicons/react/24/outline';

export const metadata: Metadata = {
  title: 'ホーム | Job Matching System',
  description: 'あなたにぴったりのバイトを見つけよう',
};

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="bg-white shadow-soft">
        <div className="container-lg">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <BriefcaseIcon className="h-8 w-8 text-primary-600" />
              <span className="ml-2 text-xl font-bold text-gray-900">
                Job Matching System
              </span>
            </div>
            <nav className="hidden md:flex space-x-8">
              <Link href="/jobs" className="text-gray-700 hover:text-primary-600">
                求人検索
              </Link>
              <Link href="/profile" className="text-gray-700 hover:text-primary-600">
                プロフィール
              </Link>
              <Link href="/login" className="btn-primary">
                ログイン
              </Link>
            </nav>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="bg-gradient-to-r from-primary-600 to-primary-700 py-20">
        <div className="container-lg text-center">
          <h1 className="text-4xl md:text-6xl font-bold text-white mb-6">
            あなたにぴったりの
            <br />
            バイトを見つけよう
          </h1>
          <p className="text-xl text-primary-100 mb-8 max-w-2xl mx-auto">
            AIが分析するパーソナライズされた求人マッチングで、
            理想の働き方を実現しましょう
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link href="/jobs" className="btn-lg bg-white text-primary-600 hover:bg-gray-50">
              <MagnifyingGlassIcon className="h-5 w-5 mr-2" />
              求人を探す
            </Link>
            <Link href="/register" className="btn-lg border-2 border-white text-white hover:bg-white hover:text-primary-600">
              <UserIcon className="h-5 w-5 mr-2" />
              無料登録
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-20 bg-white">
        <div className="container-lg">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              なぜJob Matching Systemが選ばれるのか
            </h2>
            <p className="text-lg text-gray-600 max-w-3xl mx-auto">
              最新のAI技術と豊富なデータ分析により、あなたの希望と経験に最適な求人をお届けします
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            <div className="card text-center">
              <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <StarIcon className="h-8 w-8 text-primary-600" />
              </div>
              <h3 className="text-xl font-semibold mb-4">AIパーソナライズ</h3>
              <p className="text-gray-600">
                あなたの応募履歴と傾向を分析し、最適な求人を自動的に見つけ出します
              </p>
            </div>

            <div className="card text-center">
              <div className="w-16 h-16 bg-success-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <MagnifyingGlassIcon className="h-8 w-8 text-success-600" />
              </div>
              <h3 className="text-xl font-semibold mb-4">豊富な求人数</h3>
              <p className="text-gray-600">
                全国の優良企業から厳選された求人情報を毎日更新しています
              </p>
            </div>

            <div className="card text-center">
              <div className="w-16 h-16 bg-warning-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <BriefcaseIcon className="h-8 w-8 text-warning-600" />
              </div>
              <h3 className="text-xl font-semibold mb-4">簡単応募</h3>
              <p className="text-gray-600">
                ワンクリックで応募可能。面倒な手続きは一切不要です
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Popular Jobs Preview */}
      <section className="py-20 bg-gray-50">
        <div className="container-lg">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              人気の求人
            </h2>
            <p className="text-lg text-gray-600">
              今週注目の求人をチェック
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="card hover:shadow-soft-md transition-shadow">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-semibold text-lg mb-1">
                      コンビニスタッフ募集
                    </h3>
                    <p className="text-gray-600 text-sm">
                      セブンイレブン 渋谷店
                    </p>
                  </div>
                  <span className="badge-primary">NEW</span>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex items-center text-sm text-gray-600">
                    <span className="font-medium">時給:</span>
                    <span className="ml-1 text-primary-600 font-semibold">1,200円〜</span>
                  </div>
                  <div className="flex items-center text-sm text-gray-600">
                    <span className="font-medium">勤務地:</span>
                    <span className="ml-1">東京都渋谷区</span>
                  </div>
                  <div className="flex items-center text-sm text-gray-600">
                    <span className="font-medium">時間:</span>
                    <span className="ml-1">シフト制</span>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 mb-4">
                  <span className="badge-success">未経験OK</span>
                  <span className="badge-primary">駅近</span>
                  <span className="badge-warning">急募</span>
                </div>

                <Link href={`/jobs/${i}`} className="btn-primary w-full">
                  詳細を見る
                </Link>
              </div>
            ))}
          </div>

          <div className="text-center mt-12">
            <Link href="/jobs" className="btn-secondary btn-lg">
              もっと見る
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-white py-12">
        <div className="container-lg">
          <div className="grid md:grid-cols-4 gap-8">
            <div>
              <div className="flex items-center mb-4">
                <BriefcaseIcon className="h-6 w-6" />
                <span className="ml-2 text-lg font-bold">Job Matching System</span>
              </div>
              <p className="text-gray-400">
                AIによるパーソナライズされた求人マッチングサービス
              </p>
            </div>

            <div>
              <h4 className="font-semibold mb-4">サービス</h4>
              <ul className="space-y-2 text-gray-400">
                <li><Link href="/jobs">求人検索</Link></li>
                <li><Link href="/companies">企業一覧</Link></li>
                <li><Link href="/areas">エリア別求人</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="font-semibold mb-4">サポート</h4>
              <ul className="space-y-2 text-gray-400">
                <li><Link href="/help">ヘルプ</Link></li>
                <li><Link href="/contact">お問い合わせ</Link></li>
                <li><Link href="/faq">よくある質問</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="font-semibold mb-4">企業情報</h4>
              <ul className="space-y-2 text-gray-400">
                <li><Link href="/about">会社概要</Link></li>
                <li><Link href="/privacy">プライバシーポリシー</Link></li>
                <li><Link href="/terms">利用規約</Link></li>
              </ul>
            </div>
          </div>

          <div className="border-t border-gray-800 mt-12 pt-8 text-center text-gray-400">
            <p>&copy; 2024 Job Matching System. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}