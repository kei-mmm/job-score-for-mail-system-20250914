'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  MagnifyingGlassIcon,
  UserIcon,
  BriefcaseIcon,
  StarIcon,
  MapPinIcon,
  CurrencyYenIcon,
  UserGroupIcon,
  ChartBarIcon,
  CheckCircleIcon,
  ArrowRightIcon,
  SparklesIcon
} from '@heroicons/react/24/outline';
import { Job, SearchFilters } from '@/types';
import { apiClient } from '@/lib/api';
import Button from '@/components/common/Button';
import JobCard from '@/components/jobs/JobCard';
import AuthGuard from '@/components/auth/AuthGuard';

export default function HomePage() {
  const router = useRouter();
  const [searchKeyword, setSearchKeyword] = useState('');
  const [featuredJobs, setFeaturedJobs] = useState<Job[]>([]);
  const [recommendedJobs, setRecommendedJobs] = useState<Job[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadFeaturedJobs();
  }, []);

  const loadFeaturedJobs = async () => {
    setIsLoading(true);
    try {
      // Load featured jobs (high score jobs)
      const featuredResponse = await apiClient.searchJobs({
        page: 1,
        per_page: 6,
        sort_by: 'score',
        sort_order: 'desc'
      });

      if (featuredResponse.success && featuredResponse.data) {
        setFeaturedJobs(featuredResponse.data.jobs);
      }

      // Load recommended jobs for authenticated users
      try {
        // For now, we'll skip recommended jobs since we need user authentication
        // const recommendedResponse = await apiClient.getRecommendedJobs('user_id', 6);
        // if (recommendedResponse.success && recommendedResponse.data) {
        //   setRecommendedJobs(recommendedResponse.data);
        // }
      } catch (error) {
        // User might not be authenticated, which is fine
        console.log('No recommended jobs available');
      }
    } catch (error) {
      console.error('Failed to load featured jobs:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchKeyword.trim()) {
      router.push(`/jobs?keyword=${encodeURIComponent(searchKeyword.trim())}`);
    } else {
      router.push('/jobs');
    }
  };

  const handleJobClick = (jobId: number) => {
    apiClient.trackUserAction(jobId, 'click', 'homepage');
    router.push(`/jobs/${jobId}`);
  };

  const features = [
    {
      icon: SparklesIcon,
      title: 'AIマッチング',
      description: 'あなたのプロフィールに基づいて最適な求人をAIが提案します'
    },
    {
      icon: MagnifyingGlassIcon,
      title: '豊富な求人',
      description: '10,000件以上の求人から理想の仕事を見つけられます'
    },
    {
      icon: UserGroupIcon,
      title: '信頼できる企業',
      description: '厳選された1,000社以上の優良企業が求人を掲載'
    },
    {
      icon: CheckCircleIcon,
      title: '簡単応募',
      description: 'ワンクリックで簡単に応募。面接までのサポートも充実'
    }
  ];

  const popularCategories = [
    { name: 'コンビニ・小売', count: 1250, href: '/jobs?keyword=コンビニ' },
    { name: 'カフェ・レストラン', count: 980, href: '/jobs?keyword=カフェ' },
    { name: '事務・オフィス', count: 750, href: '/jobs?keyword=事務' },
    { name: '配達・物流', count: 650, href: '/jobs?keyword=配達' },
    { name: '塾・教育', count: 420, href: '/jobs?keyword=塾' },
    { name: 'その他', count: 500, href: '/jobs' }
  ];

  return (
    <AuthGuard requireAuth={false}>
      <div className="min-h-screen bg-white">

        {/* Hero Section */}
        <section className="bg-gradient-to-br from-primary-600 to-primary-800 text-white">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
            <div className="text-center">
              <h1 className="text-4xl md:text-6xl font-bold mb-6">
                あなたにぴったりの
                <br />
                <span className="text-primary-200">求人を見つけよう</span>
              </h1>
              <p className="text-xl md:text-2xl text-primary-100 mb-8 max-w-3xl mx-auto">
                AIが分析したパーソナライズされた求人マッチングで、
                理想の働き方を実現しましょう
              </p>

              {/* Search Form */}
              <form onSubmit={handleQuickSearch} className="max-w-2xl mx-auto">
                <div className="flex flex-col sm:flex-row gap-4 bg-white rounded-lg p-4 shadow-lg">
                  <div className="flex-1">
                    <input
                      type="text"
                      value={searchKeyword}
                      onChange={(e) => setSearchKeyword(e.target.value)}
                      placeholder="職種、エリア、キーワードで検索..."
                      className="w-full px-4 py-3 text-gray-900 border-0 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                    />
                  </div>
                  <Button
                    type="submit"
                    variant="primary"
                    size="lg"
                    className="sm:w-auto w-full"
                  >
                    <MagnifyingGlassIcon className="h-5 w-5 mr-2" />
                    求人を探す
                  </Button>
                </div>
              </form>

              {/* Stats */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-8 mt-12">
                <div>
                  <div className="text-3xl font-bold text-primary-200">10,000+</div>
                  <div className="text-primary-100">掲載求人数</div>
                </div>
                <div>
                  <div className="text-3xl font-bold text-primary-200">1,000+</div>
                  <div className="text-primary-100">登録企業数</div>
                </div>
                <div>
                  <div className="text-3xl font-bold text-primary-200">50,000+</div>
                  <div className="text-primary-100">登録ユーザー数</div>
                </div>
                <div>
                  <div className="text-3xl font-bold text-primary-200">95%</div>
                  <div className="text-primary-100">マッチング成功率</div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Popular Categories */}
        <section className="py-16 bg-gray-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-12">
              <h2 className="text-3xl font-bold text-gray-900 mb-4">
                人気のカテゴリー
              </h2>
              <p className="text-gray-600 max-w-2xl mx-auto">
                多くの方に選ばれている人気の職種から探してみましょう
              </p>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-3 gap-6">
              {popularCategories.map((category) => (
                <Link
                  key={category.name}
                  href={category.href}
                  className="bg-white rounded-lg p-6 shadow-sm border border-gray-200 hover:shadow-md transition-shadow group"
                >
                  <h3 className="font-semibold text-gray-900 mb-2 group-hover:text-primary-600">
                    {category.name}
                  </h3>
                  <p className="text-sm text-gray-500">
                    {category.count.toLocaleString()}件の求人
                  </p>
                  <ArrowRightIcon className="h-5 w-5 text-gray-400 mt-2 group-hover:text-primary-600 transition-colors" />
                </Link>
              ))}
            </div>
          </div>
        </section>

        {/* Featured Jobs */}
        <section className="py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-12">
              <h2 className="text-3xl font-bold text-gray-900 mb-4">
                注目の求人
              </h2>
              <p className="text-gray-600 max-w-2xl mx-auto">
                今週特に人気の高い求人をピックアップしました
              </p>
            </div>

            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {[...Array(6)].map((_, i) => (
                  <div key={i} className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 animate-pulse">
                    <div className="h-4 bg-gray-300 rounded mb-4"></div>
                    <div className="h-4 bg-gray-300 rounded w-2/3 mb-2"></div>
                    <div className="h-4 bg-gray-300 rounded w-1/2"></div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {featuredJobs.map((job) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    onJobClick={() => handleJobClick(job.id)}
                    showScore={true}
                  />
                ))}
              </div>
            )}

            <div className="text-center mt-8">
              <Link href="/jobs">
                <Button variant="outline" size="lg">
                  すべての求人を見る
                  <ArrowRightIcon className="h-5 w-5 ml-2" />
                </Button>
              </Link>
            </div>
          </div>
        </section>

        {/* Recommended Jobs (for authenticated users) */}
        {recommendedJobs.length > 0 && (
          <section className="py-16 bg-gray-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="text-center mb-12">
                <h2 className="text-3xl font-bold text-gray-900 mb-4">
                  あなたへのおすすめ
                </h2>
                <p className="text-gray-600 max-w-2xl mx-auto">
                  プロフィール情報を基にAIが選んだおすすめの求人です
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {recommendedJobs.map((job) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    onJobClick={() => handleJobClick(job.id)}
                    showScore={true}
                  />
                ))}
              </div>

              <div className="text-center mt-8">
                <Link href="/jobs?recommend=true">
                  <Button variant="primary" size="lg">
                    おすすめ求人をもっと見る
                    <ArrowRightIcon className="h-5 w-5 ml-2" />
                  </Button>
                </Link>
              </div>
            </div>
          </section>
        )}

        {/* Features */}
        <section className="py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="text-center mb-12">
              <h2 className="text-3xl font-bold text-gray-900 mb-4">
                Job Matching Systemの特徴
              </h2>
              <p className="text-gray-600 max-w-2xl mx-auto">
                最新のAI技術を活用した革新的な求人マッチングサービス
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div
                    key={feature.title}
                    className="text-center group"
                  >
                    <div className="mx-auto h-12 w-12 text-primary-600 mb-4 group-hover:scale-110 transition-transform">
                      <Icon className="h-full w-full" />
                    </div>
                    <h3 className="text-lg font-semibold text-gray-900 mb-2">
                      {feature.title}
                    </h3>
                    <p className="text-gray-600">
                      {feature.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="py-16 bg-primary-600 text-white">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
            <h2 className="text-3xl font-bold mb-4">
              今すぐ始めよう
            </h2>
            <p className="text-xl text-primary-100 mb-8">
              無料登録で、あなただけのおすすめ求人をAIが提案します
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link href="/register">
                <Button variant="secondary" size="lg" className="bg-white text-primary-600 hover:bg-gray-100">
                  無料で会員登録
                </Button>
              </Link>
              <Link href="/jobs">
                <Button variant="outline" size="lg" className="border-white text-white hover:bg-white hover:text-primary-600">
                  求人を探す
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </div>
    </AuthGuard>
  );
}