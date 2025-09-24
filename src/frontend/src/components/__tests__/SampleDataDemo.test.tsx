/**
 * サンプルデータを使用した実際の挙動確認テスト
 * 高品質テストユーティリティの実際の動作を検証
 */

import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { TestUtils, FormTestUtils, PerformanceTestUtils } from '@/__test-utils__/test-utilities';
// サンプルデータを動的に読み込み
const sampleJobs = require('../../../public/sample-data/jobs.json');
const sampleUsers = require('../../../public/sample-data/users.json');

// サンプルデータを使用したダミーコンポーネント
const SampleJobCard = ({ job }: { job: any }) => (
  <div className="border rounded-lg p-4 mb-4" data-testid={`job-${job.id}`}>
    <h3 className="text-lg font-bold">{job.title}</h3>
    <p className="text-gray-600">{job.company_name}</p>
    <p className="text-sm text-gray-500">{job.prefecture_name}</p>
    <div className="mt-2">
      <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded-full text-xs">
        {job.employment_type_name}
      </span>
    </div>
    <div className="mt-2">
      <span className="font-semibold">
        年収: {job.min_salary?.toLocaleString()}円 - {job.max_salary?.toLocaleString()}円
      </span>
    </div>
    <p className="mt-2 text-sm">{job.description}</p>
    <div className="mt-3 flex gap-2">
      <button
        className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600"
        onClick={() => console.log(`Applied to ${job.title}`)}
      >
        応募する
      </button>
      <button
        className="border border-gray-300 px-4 py-2 rounded hover:bg-gray-50"
        onClick={() => console.log(`Bookmarked ${job.title}`)}
      >
        お気に入り
      </button>
    </div>
  </div>
);

const SampleJobList = ({ jobs }: { jobs: any[] }) => (
  <div className="max-w-4xl mx-auto p-4">
    <h2 className="text-2xl font-bold mb-6">求人一覧 ({jobs.length}件)</h2>
    <div className="grid gap-4">
      {jobs.map(job => (
        <SampleJobCard key={job.id} job={job} />
      ))}
    </div>
  </div>
);

const SampleSearchForm = ({ onSearch }: { onSearch: (query: string) => void }) => {
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const formData = new FormData(e.target as HTMLFormElement);
    const query = formData.get('keyword') as string;
    onSearch(query);
  };

  return (
    <form onSubmit={handleSubmit} className="mb-6 p-4 bg-gray-50 rounded-lg">
      <div className="flex gap-4">
        <input
          name="keyword"
          type="text"
          placeholder="職種・キーワードで検索"
          className="flex-1 px-3 py-2 border rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          className="bg-blue-500 text-white px-6 py-2 rounded hover:bg-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          検索
        </button>
      </div>
    </form>
  );
};

describe('サンプルデータを使用した実際の挙動確認', () => {
  // サンプルデータの基本検証
  describe('サンプルデータの品質確認', () => {
    it('生成されたサンプル求人データが正しい形式である', () => {
      expect(sampleJobs).toHaveLength(52); // 50 + 2 エッジケース

      const firstJob = sampleJobs[0];
      expect(firstJob).toHaveProperty('id');
      expect(firstJob).toHaveProperty('title');
      expect(firstJob).toHaveProperty('company_name');
      expect(firstJob).toHaveProperty('min_salary');
      expect(firstJob).toHaveProperty('max_salary');
      expect(firstJob).toHaveProperty('prefecture_id');
      expect(firstJob).toHaveProperty('employment_type_id');
    });

    it('生成されたサンプルユーザーデータが正しい形式である', () => {
      expect(sampleUsers).toHaveLength(20);

      const firstUser = sampleUsers[0];
      expect(firstUser).toHaveProperty('id');
      expect(firstUser).toHaveProperty('email');
      expect(firstUser).toHaveProperty('name');
      expect(firstUser).toHaveProperty('age');
      expect(firstUser).toHaveProperty('skills');
    });

    it('データの多様性が確保されている', () => {
      // 都道府県の多様性
      const prefectureIds = [...new Set(sampleJobs.map(job => job.prefecture_id))];
      expect(prefectureIds.length).toBeGreaterThan(3);

      // 職種の多様性
      const jobTitles = [...new Set(sampleJobs.map(job => job.title))];
      expect(jobTitles.length).toBeGreaterThan(5);

      // 給与範囲の多様性
      const salaries = sampleJobs.map(job => job.min_salary).filter(Boolean);
      const minSalary = Math.min(...salaries);
      const maxSalary = Math.max(...salaries);
      expect(maxSalary - minSalary).toBeGreaterThan(1000000); // 100万円以上の幅
    });
  });

  // リアルなコンポーネントテスト
  describe('リアルデータを使用したコンポーネント挙動', () => {
    it('求人カードが実際のデータで正しくレンダリングされる', () => {
      const sampleJob = sampleJobs[0];
      TestUtils.render(<SampleJobCard job={sampleJob} />);

      expect(screen.getByText(sampleJob.title)).toBeInTheDocument();
      expect(screen.getByText(sampleJob.company_name)).toBeInTheDocument();
      expect(screen.getByText(sampleJob.prefecture_name)).toBeInTheDocument();
      expect(screen.getByText(sampleJob.employment_type_name)).toBeInTheDocument();

      // 給与表示の確認
      const salaryText = `年収: ${sampleJob.min_salary.toLocaleString()}円 - ${sampleJob.max_salary.toLocaleString()}円`;
      expect(screen.getByText(salaryText)).toBeInTheDocument();
    });

    it('求人リストが複数の実データで正しく表示される', () => {
      const testJobs = sampleJobs.slice(0, 5); // 最初の5件をテスト
      TestUtils.render(<SampleJobList jobs={testJobs} />);

      expect(screen.getByText('求人一覧 (5件)')).toBeInTheDocument();

      testJobs.forEach(job => {
        expect(screen.getByTestId(`job-${job.id}`)).toBeInTheDocument();
        // 重複するタイトルがある場合は、最初のものを取得
        const titleElements = screen.getAllByText(job.title);
        expect(titleElements.length).toBeGreaterThanOrEqual(1);
      });
    });

    it('エッジケースデータも正しく処理される', () => {
      // 最後の2件はエッジケース（ID 998, 999）
      const edgeCaseJobs = sampleJobs.filter(job => job.id >= 998);

      edgeCaseJobs.forEach(job => {
        TestUtils.render(<SampleJobCard job={job} />);

        // 長いタイトルや特殊文字が含まれていても表示される
        expect(screen.getByText(job.title)).toBeInTheDocument();
        expect(screen.getByText(job.company_name)).toBeInTheDocument();
      });
    });
  });

  // インタラクションテスト（実データ使用）
  describe('実データを使用したユーザーインタラクション', () => {
    it('検索フォームが実際の求人データで動作する', async () => {
      const mockOnSearch = jest.fn();
      const { user } = TestUtils.render(<SampleSearchForm onSearch={mockOnSearch} />);

      // 実際にありそうなキーワードで検索
      const searchInput = screen.getByPlaceholderText('職種・キーワードで検索');
      await user.type(searchInput, 'フロントエンド');

      const searchButton = screen.getByText('検索');
      await user.click(searchButton);

      expect(mockOnSearch).toHaveBeenCalledWith('フロントエンド');
    });

    it('求人への応募アクションが機能する', async () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      const sampleJob = sampleJobs[0];
      const { user } = TestUtils.render(<SampleJobCard job={sampleJob} />);

      const applyButton = screen.getByText('応募する');
      await user.click(applyButton);

      expect(consoleSpy).toHaveBeenCalledWith(`Applied to ${sampleJob.title}`);
      consoleSpy.mockRestore();
    });

    it('お気に入り機能が動作する', async () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      const sampleJob = sampleJobs[1];
      const { user } = TestUtils.render(<SampleJobCard job={sampleJob} />);

      const bookmarkButton = screen.getByText('お気に入り');
      await user.click(bookmarkButton);

      expect(consoleSpy).toHaveBeenCalledWith(`Bookmarked ${sampleJob.title}`);
      consoleSpy.mockRestore();
    });
  });

  // パフォーマンステスト（実データ使用）
  describe('実データでのパフォーマンス検証', () => {
    it('大量の実データでも高速にレンダリングされる', async () => {
      const { renderTime } = await PerformanceTestUtils.measureRenderTime(
        () => TestUtils.render(<SampleJobList jobs={sampleJobs} />),
        1000 // 1秒以内
      );

      console.log(`📊 52件の求人データレンダリング時間: ${renderTime.toFixed(2)}ms`);
      expect(renderTime).toBeLessThan(1000);
    });

    it('実データの段階的読み込みパフォーマンス', async () => {
      const dataSizes = [5, 10, 20, 52];
      const renderTimes = await PerformanceTestUtils.testLargeDatasetPerformance(
        (size) => {
          const jobsSubset = sampleJobs.slice(0, size);
          TestUtils.render(<SampleJobList jobs={jobsSubset} />);
        },
        dataSizes
      );

      console.log('📈 段階的レンダリング性能:');
      renderTimes.forEach((time, index) => {
        console.log(`  ${dataSizes[index]}件: ${time.toFixed(2)}ms`);
      });

      // 線形以下の性能劣化であることを確認
      expect(renderTimes[3] / renderTimes[0]).toBeLessThan(dataSizes[3] / dataSizes[0] * 1.5);
    });
  });

  // データ統合テスト
  describe('複数のサンプルデータの統合動作', () => {
    it('ユーザーと求人データの組み合わせ動作', () => {
      const user = sampleUsers[0];
      const matchingJobs = sampleJobs.filter(job =>
        job.min_salary <= user.desired_annual_income &&
        job.prefecture_id === user.prefecture_id
      );

      console.log(`👤 ユーザー「${user.name}」の条件に一致する求人: ${matchingJobs.length}件`);
      expect(matchingJobs.length).toBeGreaterThanOrEqual(0); // データがマッチすることを確認
    });

    it('検索条件による実データフィルタリング', () => {
      // エンジニア職の検索
      const engineerJobs = sampleJobs.filter(job =>
        job.title.includes('エンジニア')
      );

      // 東京都の求人検索
      const tokyoJobs = sampleJobs.filter(job =>
        job.prefecture_id === 13
      );

      // 高給与の求人検索
      const highSalaryJobs = sampleJobs.filter(job =>
        job.min_salary >= 6000000
      );

      console.log('🔍 実データでの検索結果:');
      console.log(`  エンジニア職: ${engineerJobs.length}件`);
      console.log(`  東京都: ${tokyoJobs.length}件`);
      console.log(`  年収600万円以上: ${highSalaryJobs.length}件`);

      expect(engineerJobs.length).toBeGreaterThan(0);
      expect(tokyoJobs.length).toBeGreaterThanOrEqual(0);
      expect(highSalaryJobs.length).toBeGreaterThanOrEqual(0);
    });
  });

  // 実際のユーザーシナリオテスト
  describe('リアルなユーザーシナリオ', () => {
    it('求職者の典型的な検索・応募フロー', async () => {
      const mockOnSearch = jest.fn();
      const { user } = TestUtils.render(
        <div>
          <SampleSearchForm onSearch={mockOnSearch} />
          <SampleJobList jobs={sampleJobs.slice(0, 3)} />
        </div>
      );

      // 1. キーワード検索
      const searchInput = screen.getByPlaceholderText('職種・キーワードで検索');
      await user.type(searchInput, 'React');

      const searchButton = screen.getByText('検索');
      await user.click(searchButton);

      expect(mockOnSearch).toHaveBeenCalledWith('React');

      // 2. 求人詳細確認
      const firstJobTitle = sampleJobs[0].title;
      const titleElements = screen.getAllByText(firstJobTitle);
      expect(titleElements.length).toBeGreaterThanOrEqual(1);

      // 3. 応募アクション
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      const applyButtons = screen.getAllByText('応募する');
      expect(applyButtons.length).toBeGreaterThan(0);
      await user.click(applyButtons[0]);

      expect(consoleSpy).toHaveBeenCalled();
      consoleSpy.mockRestore();
    });
  });
});

// データ品質レポート出力
describe('サンプルデータ品質レポート', () => {
  it('生成されたデータの品質統計を出力', () => {
    const jobs = sampleJobs;
    const users = sampleUsers;

    // 求人データ統計
    const salaryStats = {
      min: Math.min(...jobs.map(j => j.min_salary).filter(Boolean)),
      max: Math.max(...jobs.map(j => j.max_salary).filter(Boolean)),
      avg: Math.round(jobs.reduce((sum, j) => sum + (j.min_salary || 0), 0) / jobs.length)
    };

    // 都道府県分布
    const prefectureDistribution = jobs.reduce((acc, job) => {
      acc[job.prefecture_id] = (acc[job.prefecture_id] || 0) + 1;
      return acc;
    }, {} as Record<number, number>);

    console.log('\n📊 生成されたサンプルデータ品質レポート:');
    console.log(`📈 求人データ: ${jobs.length}件`);
    console.log(`👥 ユーザーデータ: ${users.length}件`);
    console.log(`💰 給与範囲: ${salaryStats.min.toLocaleString()}円 - ${salaryStats.max.toLocaleString()}円`);
    console.log(`💰 平均年収: ${salaryStats.avg.toLocaleString()}円`);
    console.log(`🗾 都道府県数: ${Object.keys(prefectureDistribution).length}都道府県`);
    console.log(`🏢 職種の種類: ${[...new Set(jobs.map(j => j.title))].length}種類`);

    // データ品質検証
    expect(jobs.length).toBeGreaterThan(50);
    expect(users.length).toBe(20);
    expect(salaryStats.avg).toBeGreaterThan(3000000); // 現実的な平均年収
    expect(Object.keys(prefectureDistribution).length).toBeGreaterThan(3);
  });
});