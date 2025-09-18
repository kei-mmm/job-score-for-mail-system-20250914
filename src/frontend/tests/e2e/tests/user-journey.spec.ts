import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';
import { JobSearchPage } from '../pages/JobSearchPage';

test.describe('新規ユーザージャーニー', () => {
  test('新規登録から求人応募までの完全フロー', async ({ page }) => {
    // Page Objects の初期化
    const loginPage = new LoginPage(page);
    const jobSearchPage = new JobSearchPage(page);

    // Step 1: 新規ユーザー登録
    await page.goto('/register');

    const testUser = {
      email: `test-${Date.now()}@example.com`,
      password: 'TestJourney123!',
      ageRange: '20-24',
      gender: '男性'
    };

    // 登録フォーム入力
    await page.locator('input[name="email"]').fill(testUser.email);
    await page.locator('input[name="password"]').fill(testUser.password);
    await page.locator('select[name="age_range"]').selectOption(testUser.ageRange);
    await page.locator('select[name="gender"]').selectOption(testUser.gender);

    // 利用規約同意
    await page.locator('input[name="terms"]').check();

    // 登録実行
    await page.locator('button[type="submit"]').click();

    // 登録成功確認
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('[data-testid="welcome-message"]')).toBeVisible();

    // Step 2: 求人検索
    await jobSearchPage.goto();

    const searchCriteria = {
      keyword: 'コンビニ',
      prefecture: '東京都',
      salary_min: '1000'
    };

    await jobSearchPage.searchJobs(searchCriteria);
    await jobSearchPage.waitForResults();

    const jobCount = await jobSearchPage.getJobCount();
    expect(jobCount).toBeGreaterThan(0);

    // 検索結果の詳細確認
    await jobSearchPage.expectJobCard(0, {
      title: 'コンビニ',
      location: '東京都'
    });

    // Step 3: 求人詳細閲覧
    await jobSearchPage.clickJob(0);

    // 求人詳細ページの確認
    await expect(page).toHaveURL(/\/jobs\/\d+/);
    await page.waitForSelector('[data-testid="job-detail"]');

    const jobTitle = await page.locator('[data-testid="job-title"]').textContent();
    expect(jobTitle).toContain('コンビニ');

    // Step 4: 求人応募
    const applyButton = page.locator('[data-testid="apply-button"]');
    await expect(applyButton).toBeVisible();
    await expect(applyButton).toBeEnabled();

    await applyButton.click();

    // 応募確認ダイアログ
    const confirmDialog = page.locator('[data-testid="apply-confirm-dialog"]');
    await expect(confirmDialog).toBeVisible();

    await page.locator('[data-testid="confirm-apply"]').click();

    // Step 5: 応募完了確認
    const successMessage = page.locator('[data-testid="apply-success"]');
    await expect(successMessage).toBeVisible();
    await expect(successMessage).toContainText('応募が完了しました');

    // Step 6: ダッシュボードで応募履歴確認
    await page.goto('/dashboard');

    const applicationHistory = page.locator('[data-testid="application-history"]');
    await expect(applicationHistory).toBeVisible();

    const latestApplication = applicationHistory.locator('[data-testid="application-item"]').first();
    await expect(latestApplication).toContainText(jobTitle || '');
    await expect(latestApplication).toContainText('応募済み');

    // Step 7: おすすめ求人の確認
    const recommendations = page.locator('[data-testid="recommendations"]');
    await expect(recommendations).toBeVisible();

    const recommendedJobs = recommendations.locator('[data-testid="job-card"]');
    const recommendCount = await recommendedJobs.count();
    expect(recommendCount).toBeGreaterThan(0);
    expect(recommendCount).toBeLessThanOrEqual(5);
  });

  test('既存ユーザーの求人検索・保存・再検索フロー', async ({ page }) => {
    const loginPage = new LoginPage(page);
    const jobSearchPage = new JobSearchPage(page);

    // Step 1: ログイン
    await loginPage.goto();
    await loginPage.login('existing@example.com', 'Password123!');
    await loginPage.expectLoginSuccess();

    // Step 2: 詳細検索条件設定
    await jobSearchPage.goto();

    const searchCriteria = {
      keyword: '飲食',
      prefecture: '大阪府',
      employment_type: 'アルバイト',
      salary_min: '1200',
      features: ['駅近', '未経験OK']
    };

    await jobSearchPage.searchJobs(searchCriteria);
    await jobSearchPage.waitForResults();

    // Step 3: 検索条件保存
    await jobSearchPage.saveSearchCriteria('飲食バイト検索_大阪');

    const saveSuccess = page.locator('[data-testid="save-success"]');
    await expect(saveSuccess).toBeVisible();

    // Step 4: 別の検索実行
    await jobSearchPage.resetFilters();
    await jobSearchPage.searchJobs({ keyword: 'IT' });

    // Step 5: 保存した検索条件で再検索
    await jobSearchPage.loadSavedCriteria('飲食バイト検索_大阪');

    // 検索条件が復元されていることを確認
    await expect(jobSearchPage.keywordInput).toHaveValue('飲食');
    await expect(jobSearchPage.prefectureSelect).toHaveValue('大阪府');
    await expect(jobSearchPage.salaryMinInput).toHaveValue('1200');

    // Step 6: お気に入り機能のテスト
    await jobSearchPage.waitForResults();
    await jobSearchPage.toggleFavorite(0);
    await jobSearchPage.expectFavoriteState(0, true);

    // Step 7: お気に入り一覧確認
    await page.goto('/favorites');
    const favoriteJobs = page.locator('[data-testid="favorite-job"]');
    await expect(favoriteJobs).toHaveCount(1);
  });
});

test.describe('レスポンシブデザインテスト', () => {
  test('モバイル端末での求人検索フロー', async ({ page }) => {
    // モバイルビューポート設定
    await page.setViewportSize({ width: 375, height: 667 });

    const jobSearchPage = new JobSearchPage(page);

    await jobSearchPage.goto();

    // モバイルレイアウトの確認
    await jobSearchPage.expectMobileLayout();

    // モバイル用フィルター操作
    await jobSearchPage.toggleFilters();
    await expect(jobSearchPage.searchFilters).toBeVisible();

    // 検索実行
    await jobSearchPage.searchJobs({ keyword: 'アルバイト' });
    await jobSearchPage.waitForResults();

    // モバイル表示での結果確認
    const jobCards = page.locator('[data-testid="job-card"]');
    await expect(jobCards.first()).toBeVisible();

    // カードタップで詳細表示
    await jobCards.first().click();
    await expect(page).toHaveURL(/\/jobs\/\d+/);

    // モバイルでの求人詳細画面確認
    const jobDetail = page.locator('[data-testid="job-detail"]');
    await expect(jobDetail).toBeVisible();

    // 応募ボタンの位置確認（画面下部に固定）
    const applyButton = page.locator('[data-testid="apply-button"]');
    await expect(applyButton).toBeVisible();
    await expect(applyButton).toHaveCSS('position', 'fixed');
  });

  test('タブレット端末での表示確認', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });

    const jobSearchPage = new JobSearchPage(page);
    await jobSearchPage.goto();

    // タブレット表示での検索実行
    await jobSearchPage.searchJobs({ keyword: 'オフィス' });
    await jobSearchPage.waitForResults();

    // グリッド表示の確認（タブレットは2列表示）
    const jobResults = page.locator('[data-testid="job-results"]');
    await expect(jobResults).toHaveClass(/grid-cols-2/);
  });
});

test.describe('アクセシビリティテスト', () => {
  test('キーボードナビゲーション', async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.goto();

    // Tab キーでのフォーカス移動テスト
    await loginPage.checkAccessibility();

    // キーボードでのログインテスト
    await loginPage.loginWithKeyboard('test@example.com', 'TestPass123!');
  });

  test('スクリーンリーダー対応', async ({ page }) => {
    await page.goto('/jobs/search');

    // ARIAラベルの確認
    const keywordInput = page.locator('input[name="keyword"]');
    await expect(keywordInput).toHaveAttribute('aria-label');

    const searchButton = page.locator('button[type="submit"]');
    await expect(searchButton).toHaveAttribute('aria-describedby');

    // フォームエラー時のARIA属性
    await searchButton.click(); // 空の状態で検索

    const errorMessage = page.locator('[aria-live="polite"]');
    await expect(errorMessage).toBeVisible();
  });
});

test.describe('パフォーマンステスト', () => {
  test('検索応答時間測定', async ({ page }) => {
    const jobSearchPage = new JobSearchPage(page);
    await jobSearchPage.goto();

    // 検索パフォーマンス測定
    const searchTime = await jobSearchPage.measureSearchPerformance();

    // 3秒以内の応答時間を期待
    expect(searchTime).toBeLessThan(3000);
  });

  test('ページ読み込み時間測定', async ({ page }) => {
    const startTime = Date.now();

    await page.goto('/jobs/search');
    await page.waitForLoadState('networkidle');

    const loadTime = Date.now() - startTime;

    // 5秒以内の読み込み時間を期待
    expect(loadTime).toBeLessThan(5000);
  });
});

test.describe('エラーハンドリングテスト', () => {
  test('ネットワークエラー時の動作', async ({ page, context }) => {
    // ネットワーク切断をシミュレート
    await context.setOffline(true);

    const jobSearchPage = new JobSearchPage(page);
    await jobSearchPage.goto();

    await jobSearchPage.searchJobs({ keyword: 'テスト' });

    // エラーメッセージの表示確認
    const errorMessage = page.locator('[data-testid="network-error"]');
    await expect(errorMessage).toBeVisible();
    await expect(errorMessage).toContainText('ネットワークエラー');

    // リトライボタンの確認
    const retryButton = page.locator('[data-testid="retry-button"]');
    await expect(retryButton).toBeVisible();
  });

  test('API エラー時の動作', async ({ page }) => {
    // APIエラーをモック
    await page.route('**/api/v1/jobs/search', route => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({
          error: 'Internal Server Error'
        })
      });
    });

    const jobSearchPage = new JobSearchPage(page);
    await jobSearchPage.goto();

    await jobSearchPage.searchJobs({ keyword: 'エラーテスト' });

    // サーバーエラーメッセージの確認
    await jobSearchPage.expectLoginError('サーバーエラーが発生しました');
  });
});

test.describe('セキュリティテスト', () => {
  test('XSSプロテクション', async ({ page }) => {
    const jobSearchPage = new JobSearchPage(page);
    await jobSearchPage.goto();

    // 悪意のあるスクリプトを検索キーワードに入力
    const maliciousScript = '<script>alert("XSS")</script>';

    await jobSearchPage.searchJobs({ keyword: maliciousScript });
    await jobSearchPage.waitForResults();

    // スクリプトが実行されずにエスケープされていることを確認
    const noResultsMessage = page.locator('[data-testid="no-results"]');
    await expect(noResultsMessage).toContainText('&lt;script&gt;');
  });

  test('CSRFプロテクション', async ({ page }) => {
    // CSRFトークンの存在確認
    await page.goto('/jobs/search');

    const csrfToken = await page.locator('meta[name="csrf-token"]').getAttribute('content');
    expect(csrfToken).toBeTruthy();
    expect(csrfToken?.length).toBeGreaterThan(10);
  });
});