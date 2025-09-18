#!/usr/bin/env node
/**
 * フロントエンドパフォーマンステスト
 * Lighthouse・Bundle Analyzer・Web Vitalsを使用した総合性能評価
 */

const lighthouse = require('lighthouse');
const chromeLauncher = require('chrome-launcher');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

class FrontendPerformanceTest {
  constructor() {
    this.results = {
      lighthouse: null,
      bundleAnalysis: null,
      buildPerformance: null,
      timestamp: new Date().toISOString()
    };
  }

  async runLighthouseTest(url = 'http://localhost:3000') {
    console.log('🔍 Lighthouse パフォーマンステスト実行中...');
    console.log(`対象URL: ${url}`);

    try {
      // Chrome を起動
      const chrome = await chromeLauncher.launch({
        chromeFlags: ['--headless', '--no-sandbox', '--disable-gpu']
      });

      // Lighthouse 設定
      const options = {
        logLevel: 'info',
        output: 'json',
        onlyCategories: ['performance', 'accessibility', 'best-practices', 'seo'],
        port: chrome.port,
      };

      // Lighthouse 実行
      const runnerResult = await lighthouse(url, options);

      // Chrome を終了
      await chrome.kill();

      // 結果解析
      const lhr = runnerResult.lhr;

      const lighthouseResults = {
        scores: {
          performance: Math.round(lhr.categories.performance.score * 100),
          accessibility: Math.round(lhr.categories.accessibility.score * 100),
          bestPractices: Math.round(lhr.categories['best-practices'].score * 100),
          seo: Math.round(lhr.categories.seo.score * 100)
        },
        metrics: {
          firstContentfulPaint: lhr.audits['first-contentful-paint'].numericValue,
          largestContentfulPaint: lhr.audits['largest-contentful-paint'].numericValue,
          firstMeaningfulPaint: lhr.audits['first-meaningful-paint'].numericValue,
          speedIndex: lhr.audits['speed-index'].numericValue,
          totalBlockingTime: lhr.audits['total-blocking-time'].numericValue,
          cumulativeLayoutShift: lhr.audits['cumulative-layout-shift'].numericValue,
          timeToInteractive: lhr.audits['interactive'].numericValue
        },
        opportunities: lhr.audits['opportunities'] ? Object.keys(lhr.audits)
          .filter(key => lhr.audits[key].scoreDisplayMode === 'numeric' && lhr.audits[key].score < 0.9)
          .map(key => ({
            audit: key,
            title: lhr.audits[key].title,
            score: lhr.audits[key].score,
            details: lhr.audits[key].description
          }))
          .slice(0, 5) : [],
        deviceEmulation: {
          userAgent: lhr.configSettings.emulatedUserAgent,
          viewport: `${lhr.configSettings.screenEmulation.width}x${lhr.configSettings.screenEmulation.height}`,
          networkThrottling: lhr.configSettings.throttlingMethod
        }
      };

      this.results.lighthouse = lighthouseResults;

      console.log('✅ Lighthouse テスト完了');
      console.log(`  パフォーマンス: ${lighthouseResults.scores.performance}/100`);
      console.log(`  アクセシビリティ: ${lighthouseResults.scores.accessibility}/100`);
      console.log(`  ベストプラクティス: ${lighthouseResults.scores.bestPractices}/100`);
      console.log(`  SEO: ${lighthouseResults.scores.seo}/100`);
      console.log(`  First Contentful Paint: ${(lighthouseResults.metrics.firstContentfulPaint / 1000).toFixed(2)}s`);
      console.log(`  Largest Contentful Paint: ${(lighthouseResults.metrics.largestContentfulPaint / 1000).toFixed(2)}s`);
      console.log(`  Cumulative Layout Shift: ${lighthouseResults.metrics.cumulativeLayoutShift.toFixed(3)}`);

      return lighthouseResults;

    } catch (error) {
      console.error('❌ Lighthouse テストエラー:', error.message);
      return {
        error: error.message,
        scores: { performance: 0, accessibility: 0, bestPractices: 0, seo: 0 },
        metrics: {}
      };
    }
  }

  runBundleAnalysis() {
    console.log('📦 バンドルサイズ分析実行中...');

    try {
      // Next.js ビルド実行（分析モード）
      console.log('  Next.js ビルド実行中...');
      const buildStart = Date.now();

      // バンドル分析を有効にしてビルド
      process.env.ANALYZE = 'true';
      execSync('npm run build', {
        cwd: process.cwd(),
        stdio: 'pipe',
        encoding: 'utf8'
      });

      const buildEnd = Date.now();
      const buildTime = buildEnd - buildStart;

      // .next/static フォルダのサイズを分析
      const staticPath = path.join(process.cwd(), '.next', 'static');
      const bundleStats = this.analyzeBundleSize(staticPath);

      const bundleResults = {
        buildTime: buildTime,
        totalSize: bundleStats.totalSize,
        jsSize: bundleStats.jsSize,
        cssSize: bundleStats.cssSize,
        imageSize: bundleStats.imageSize,
        chunkCount: bundleStats.chunkCount,
        largestChunks: bundleStats.largestChunks,
        recommendations: this.generateBundleRecommendations(bundleStats)
      };

      this.results.bundleAnalysis = bundleResults;

      console.log('✅ バンドル分析完了');
      console.log(`  ビルド時間: ${(buildTime / 1000).toFixed(2)}秒`);
      console.log(`  総バンドルサイズ: ${(bundleResults.totalSize / 1024 / 1024).toFixed(2)}MB`);
      console.log(`  JavaScript: ${(bundleResults.jsSize / 1024 / 1024).toFixed(2)}MB`);
      console.log(`  CSS: ${(bundleResults.cssSize / 1024).toFixed(2)}KB`);
      console.log(`  チャンク数: ${bundleResults.chunkCount}個`);

      return bundleResults;

    } catch (error) {
      console.error('❌ バンドル分析エラー:', error.message);
      return {
        error: error.message,
        buildTime: 0,
        totalSize: 0,
        jsSize: 0,
        cssSize: 0,
        chunkCount: 0
      };
    }
  }

  analyzeBundleSize(staticPath) {
    const stats = {
      totalSize: 0,
      jsSize: 0,
      cssSize: 0,
      imageSize: 0,
      chunkCount: 0,
      largestChunks: []
    };

    try {
      if (!fs.existsSync(staticPath)) {
        return stats;
      }

      const analyzeDirectory = (dirPath) => {
        const files = fs.readdirSync(dirPath);

        for (const file of files) {
          const filePath = path.join(dirPath, file);
          const fileStat = fs.statSync(filePath);

          if (fileStat.isDirectory()) {
            analyzeDirectory(filePath);
          } else {
            const fileSize = fileStat.size;
            stats.totalSize += fileSize;

            const ext = path.extname(file).toLowerCase();
            if (ext === '.js') {
              stats.jsSize += fileSize;
              stats.chunkCount++;
              stats.largestChunks.push({
                name: file,
                size: fileSize,
                type: 'javascript'
              });
            } else if (ext === '.css') {
              stats.cssSize += fileSize;
              stats.largestChunks.push({
                name: file,
                size: fileSize,
                type: 'css'
              });
            } else if (['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp'].includes(ext)) {
              stats.imageSize += fileSize;
            }
          }
        }
      };

      analyzeDirectory(staticPath);

      // 最大チャンクでソート
      stats.largestChunks.sort((a, b) => b.size - a.size);
      stats.largestChunks = stats.largestChunks.slice(0, 10); // 上位10個

    } catch (error) {
      console.error('バンドルサイズ分析エラー:', error.message);
    }

    return stats;
  }

  generateBundleRecommendations(bundleStats) {
    const recommendations = [];

    // 大きすぎるバンドルサイズ
    if (bundleStats.totalSize > 5 * 1024 * 1024) { // 5MB以上
      recommendations.push({
        type: 'warning',
        title: 'バンドルサイズが大きすぎます',
        description: '総バンドルサイズが5MBを超えています。コード分割を検討してください。',
        impact: 'high'
      });
    }

    // 大きなJavaScriptチャンク
    if (bundleStats.jsSize > 3 * 1024 * 1024) { // 3MB以上
      recommendations.push({
        type: 'warning',
        title: 'JavaScriptバンドルが大きすぎます',
        description: 'JavaScriptファイルが3MBを超えています。dynamic importを使用してください。',
        impact: 'high'
      });
    }

    // 多すぎるチャンク数
    if (bundleStats.chunkCount > 50) {
      recommendations.push({
        type: 'info',
        title: 'チャンク数が多すぎます',
        description: 'チャンク数が多すぎると HTTP/2 でも性能に影響する可能性があります。',
        impact: 'medium'
      });
    }

    // 良好な状態
    if (bundleStats.totalSize < 2 * 1024 * 1024 && bundleStats.jsSize < 1 * 1024 * 1024) {
      recommendations.push({
        type: 'success',
        title: 'バンドルサイズは最適化されています',
        description: 'バンドルサイズは推奨範囲内です。',
        impact: 'positive'
      });
    }

    return recommendations;
  }

  measureBuildPerformance() {
    console.log('⚡ ビルドパフォーマンステスト実行中...');

    const buildResults = {
      development: null,
      production: null,
      typeCheck: null,
      lint: null
    };

    try {
      // 開発ビルドテスト
      console.log('  開発ビルド速度測定中...');
      const devStart = Date.now();
      execSync('npm run dev -- --turbo', {
        cwd: process.cwd(),
        stdio: 'pipe',
        timeout: 30000 // 30秒でタイムアウト
      });
      const devEnd = Date.now();
      buildResults.development = {
        duration: devEnd - devStart,
        success: true
      };

    } catch (error) {
      console.log('  開発ビルド: タイムアウトまたはエラー（通常の動作）');
      buildResults.development = {
        duration: 30000,
        success: false,
        note: 'Dev server timeout (expected behavior)'
      };
    }

    try {
      // 本番ビルドテスト
      console.log('  本番ビルド速度測定中...');
      const prodStart = Date.now();
      execSync('npm run build', {
        cwd: process.cwd(),
        stdio: 'pipe'
      });
      const prodEnd = Date.now();
      buildResults.production = {
        duration: prodEnd - prodStart,
        success: true
      };

      console.log(`    本番ビルド: ${(buildResults.production.duration / 1000).toFixed(2)}秒`);

    } catch (error) {
      console.error('  本番ビルドエラー:', error.message);
      buildResults.production = {
        duration: 0,
        success: false,
        error: error.message
      };
    }

    try {
      // TypeScript型チェック
      console.log('  TypeScript型チェック速度測定中...');
      const typeStart = Date.now();
      execSync('npm run type-check', {
        cwd: process.cwd(),
        stdio: 'pipe'
      });
      const typeEnd = Date.now();
      buildResults.typeCheck = {
        duration: typeEnd - typeStart,
        success: true
      };

      console.log(`    型チェック: ${(buildResults.typeCheck.duration / 1000).toFixed(2)}秒`);

    } catch (error) {
      console.error('  型チェックエラー:', error.message);
      buildResults.typeCheck = {
        duration: 0,
        success: false,
        error: error.message
      };
    }

    try {
      // ESLint チェック
      console.log('  ESLint チェック速度測定中...');
      const lintStart = Date.now();
      execSync('npm run lint', {
        cwd: process.cwd(),
        stdio: 'pipe'
      });
      const lintEnd = Date.now();
      buildResults.lint = {
        duration: lintEnd - lintStart,
        success: true
      };

      console.log(`    ESLint: ${(buildResults.lint.duration / 1000).toFixed(2)}秒`);

    } catch (error) {
      console.error('  ESLintエラー:', error.message);
      buildResults.lint = {
        duration: 0,
        success: false,
        error: error.message
      };
    }

    this.results.buildPerformance = buildResults;

    console.log('✅ ビルドパフォーマンステスト完了');
    return buildResults;
  }

  generatePerformanceReport() {
    const report = {
      summary: {
        testDate: this.results.timestamp,
        overallScore: this.calculateOverallScore(),
        recommendations: this.generateOverallRecommendations()
      },
      lighthouse: this.results.lighthouse,
      bundleAnalysis: this.results.bundleAnalysis,
      buildPerformance: this.results.buildPerformance,
      webVitalsTargets: {
        LCP: { target: 2500, unit: 'ms', description: 'Largest Contentful Paint' },
        FID: { target: 100, unit: 'ms', description: 'First Input Delay' },
        CLS: { target: 0.1, unit: 'score', description: 'Cumulative Layout Shift' },
        FCP: { target: 1800, unit: 'ms', description: 'First Contentful Paint' },
        TTI: { target: 3800, unit: 'ms', description: 'Time to Interactive' }
      }
    };

    return report;
  }

  calculateOverallScore() {
    let totalScore = 0;
    let maxScore = 0;

    // Lighthouse スコア (40%)
    if (this.results.lighthouse && this.results.lighthouse.scores) {
      const lhAvg = Object.values(this.results.lighthouse.scores).reduce((a, b) => a + b, 0) / 4;
      totalScore += lhAvg * 0.4;
      maxScore += 100 * 0.4;
    }

    // バンドルサイズスコア (30%)
    if (this.results.bundleAnalysis && !this.results.bundleAnalysis.error) {
      const bundleScore = this.calculateBundleScore();
      totalScore += bundleScore * 0.3;
      maxScore += 100 * 0.3;
    }

    // ビルド速度スコア (30%)
    if (this.results.buildPerformance) {
      const buildScore = this.calculateBuildScore();
      totalScore += buildScore * 0.3;
      maxScore += 100 * 0.3;
    }

    return maxScore > 0 ? Math.round((totalScore / maxScore) * 100) : 0;
  }

  calculateBundleScore() {
    const bundle = this.results.bundleAnalysis;
    if (!bundle || bundle.error) return 0;

    let score = 100;

    // バンドルサイズペナルティ
    const totalSizeMB = bundle.totalSize / (1024 * 1024);
    if (totalSizeMB > 5) score -= 30;
    else if (totalSizeMB > 3) score -= 20;
    else if (totalSizeMB > 2) score -= 10;

    // JSサイズペナルティ
    const jsSizeMB = bundle.jsSize / (1024 * 1024);
    if (jsSizeMB > 3) score -= 20;
    else if (jsSizeMB > 2) score -= 10;
    else if (jsSizeMB > 1) score -= 5;

    // ビルド速度ペナルティ
    const buildTimeSeconds = bundle.buildTime / 1000;
    if (buildTimeSeconds > 60) score -= 15;
    else if (buildTimeSeconds > 30) score -= 10;
    else if (buildTimeSeconds > 15) score -= 5;

    return Math.max(0, score);
  }

  calculateBuildScore() {
    const build = this.results.buildPerformance;
    if (!build) return 0;

    let score = 100;

    // 本番ビルド速度
    if (build.production && build.production.success) {
      const prodSeconds = build.production.duration / 1000;
      if (prodSeconds > 120) score -= 30;
      else if (prodSeconds > 60) score -= 20;
      else if (prodSeconds > 30) score -= 10;
    } else if (build.production && !build.production.success) {
      score -= 40; // ビルド失敗
    }

    // 型チェック速度
    if (build.typeCheck && build.typeCheck.success) {
      const typeSeconds = build.typeCheck.duration / 1000;
      if (typeSeconds > 30) score -= 15;
      else if (typeSeconds > 15) score -= 10;
      else if (typeSeconds > 10) score -= 5;
    } else if (build.typeCheck && !build.typeCheck.success) {
      score -= 20; // 型チェック失敗
    }

    // Lint速度
    if (build.lint && build.lint.success) {
      const lintSeconds = build.lint.duration / 1000;
      if (lintSeconds > 20) score -= 10;
      else if (lintSeconds > 10) score -= 5;
    } else if (build.lint && !build.lint.success) {
      score -= 15; // Lint失敗
    }

    return Math.max(0, score);
  }

  generateOverallRecommendations() {
    const recommendations = [];

    // Lighthouse 推奨事項
    if (this.results.lighthouse && this.results.lighthouse.scores) {
      if (this.results.lighthouse.scores.performance < 90) {
        recommendations.push({
          category: 'Performance',
          priority: 'high',
          title: 'Lighthouseパフォーマンススコア改善',
          description: 'パフォーマンススコアが90未満です。画像最適化、コード分割、キャッシュ戦略を見直してください。'
        });
      }
    }

    // バンドル推奨事項
    if (this.results.bundleAnalysis && this.results.bundleAnalysis.recommendations) {
      this.results.bundleAnalysis.recommendations.forEach(rec => {
        if (rec.impact === 'high') {
          recommendations.push({
            category: 'Bundle Size',
            priority: 'high',
            title: rec.title,
            description: rec.description
          });
        }
      });
    }

    // ビルド推奨事項
    if (this.results.buildPerformance) {
      const build = this.results.buildPerformance;
      if (build.production && build.production.duration > 60000) {
        recommendations.push({
          category: 'Build Performance',
          priority: 'medium',
          title: 'ビルド時間の最適化',
          description: 'ビルド時間が60秒を超えています。SWCの使用やキャッシュ戦略の見直しを検討してください。'
        });
      }
    }

    return recommendations;
  }

  async runAllTests() {
    console.log('🚀 フロントエンドパフォーマンステスト開始');
    console.log('=' * 60);

    // 1. ビルドパフォーマンステスト
    console.log('\n📋 1. ビルドパフォーマンステスト');
    this.measureBuildPerformance();

    // 2. バンドル分析
    console.log('\n📦 2. バンドルサイズ分析');
    this.runBundleAnalysis();

    // 3. Lighthouse テスト (要サーバー起動)
    console.log('\n🔍 3. Lighthouse パフォーマンステスト');
    console.log('注意: このテストはNext.jsサーバーが起動している必要があります');

    try {
      await this.runLighthouseTest();
    } catch (error) {
      console.log('⚠️  Lighthouse テストをスキップ: サーバーが起動していない可能性があります');
      this.results.lighthouse = {
        error: 'Server not available',
        scores: { performance: 0, accessibility: 0, bestPractices: 0, seo: 0 },
        metrics: {}
      };
    }

    // レポート生成
    console.log('\n📊 4. 総合レポート生成');
    const report = this.generatePerformanceReport();

    // レポート出力
    const reportPath = path.join(process.cwd(), 'FRONTEND_PERFORMANCE_REPORT.json');
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));

    console.log('\n✅ フロントエンドパフォーマンステスト完了');
    console.log(`📄 詳細レポート: ${reportPath}`);
    console.log(`🏆 総合スコア: ${report.summary.overallScore}/100`);

    return report;
  }
}

// メイン実行
if (require.main === module) {
  const tester = new FrontendPerformanceTest();
  tester.runAllTests().catch(console.error);
}

module.exports = FrontendPerformanceTest;