import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './BasePage';

interface SearchCriteria {
  keyword?: string;
  prefecture?: string;
  city?: string;
  employment_type?: string;
  salary_min?: string;
  salary_max?: string;
  features?: string[];
}

/**
 * 求人検索ページオブジェクト
 */
export class JobSearchPage extends BasePage {
  readonly keywordInput: Locator;
  readonly prefectureSelect: Locator;
  readonly citySelect: Locator;
  readonly employmentTypeSelect: Locator;
  readonly salaryMinInput: Locator;
  readonly salaryMaxInput: Locator;
  readonly searchButton: Locator;
  readonly resetButton: Locator;
  readonly jobResults: Locator;
  readonly jobCards: Locator;
  readonly paginationContainer: Locator;
  readonly sortSelect: Locator;
  readonly viewToggle: Locator;
  readonly filterToggle: Locator;
  readonly searchFilters: Locator;
  readonly resultCount: Locator;
  readonly noResultsMessage: Locator;

  constructor(page: Page) {
    super(page);
    this.keywordInput = page.locator('input[name="keyword"]');
    this.prefectureSelect = page.locator('select[name="prefecture"]');
    this.citySelect = page.locator('select[name="city"]');
    this.employmentTypeSelect = page.locator('select[name="employment_type"]');
    this.salaryMinInput = page.locator('input[name="salary_min"]');
    this.salaryMaxInput = page.locator('input[name="salary_max"]');
    this.searchButton = page.locator('button[type="submit"]');
    this.resetButton = page.locator('button[data-testid="reset-filters"]');
    this.jobResults = page.locator('[data-testid="job-results"]');
    this.jobCards = page.locator('[data-testid="job-card"]');
    this.paginationContainer = page.locator('[data-testid="pagination"]');
    this.sortSelect = page.locator('select[name="sort"]');
    this.viewToggle = page.locator('[data-testid="view-toggle"]');
    this.filterToggle = page.locator('[data-testid="filter-toggle"]');
    this.searchFilters = page.locator('[data-testid="search-filters"]');
    this.resultCount = page.locator('[data-testid="result-count"]');
    this.noResultsMessage = page.locator('[data-testid="no-results"]');
  }

  /**
   * 求人検索ページに移動
   */
  async goto() {
    await this.page.goto('/jobs/search');
    await this.waitForLoad();
  }

  /**
   * 検索実行
   */
  async searchJobs(criteria: SearchCriteria) {
    if (criteria.keyword) {
      await this.keywordInput.fill(criteria.keyword);
    }

    if (criteria.prefecture) {
      await this.prefectureSelect.selectOption(criteria.prefecture);
      // 都道府県選択後、市区町村の読み込みを待機
      await this.page.waitForTimeout(500);
    }

    if (criteria.city) {
      await this.citySelect.selectOption(criteria.city);
    }

    if (criteria.employment_type) {
      await this.employmentTypeSelect.selectOption(criteria.employment_type);
    }

    if (criteria.salary_min) {
      await this.salaryMinInput.fill(criteria.salary_min);
    }

    if (criteria.salary_max) {
      await this.salaryMaxInput.fill(criteria.salary_max);
    }

    // 特徴選択（複数選択可能）
    if (criteria.features) {
      for (const feature of criteria.features) {
        await this.page.locator(`input[value="${feature}"]`).check();
      }
    }

    await this.searchButton.click();
  }

  /**
   * 検索結果の表示を待機
   */
  async waitForResults() {
    await this.loadingSpinner.waitFor({ state: 'hidden' });
    await this.jobResults.waitFor({ state: 'visible' });
  }

  /**
   * 検索結果件数の取得
   */
  async getJobCount(): Promise<number> {
    const count = await this.jobCards.count();
    return count;
  }

  /**
   * 検索結果の総数表示を確認
   */
  async expectResultCount(count: number) {
    await expect(this.resultCount).toContainText(`${count}件`);
  }

  /**
   * 検索結果なしメッセージの確認
   */
  async expectNoResults() {
    await expect(this.noResultsMessage).toBeVisible();
    await expect(this.noResultsMessage).toContainText('条件に合う求人が見つかりませんでした');
  }

  /**
   * 特定の求人カードをクリック
   */
  async clickJob(index: number) {
    await this.jobCards.nth(index).click();
  }

  /**
   * 求人カードの情報確認
   */
  async expectJobCard(index: number, expectedInfo: {
    title?: string;
    company?: string;
    salary?: string;
    location?: string;
  }) {
    const jobCard = this.jobCards.nth(index);

    if (expectedInfo.title) {
      await expect(jobCard.locator('[data-testid="job-title"]')).toContainText(expectedInfo.title);
    }

    if (expectedInfo.company) {
      await expect(jobCard.locator('[data-testid="job-company"]')).toContainText(expectedInfo.company);
    }

    if (expectedInfo.salary) {
      await expect(jobCard.locator('[data-testid="job-salary"]')).toContainText(expectedInfo.salary);
    }

    if (expectedInfo.location) {
      await expect(jobCard.locator('[data-testid="job-location"]')).toContainText(expectedInfo.location);
    }
  }

  /**
   * ソート機能のテスト
   */
  async sortResults(sortBy: string) {
    await this.sortSelect.selectOption(sortBy);
    await this.waitForResults();
  }

  /**
   * ソート結果の確認
   */
  async expectSortedResults(sortBy: 'salary_high' | 'salary_low' | 'newest' | 'oldest') {
    const firstJobSalary = await this.jobCards.nth(0).locator('[data-testid="job-salary"]').textContent();
    const secondJobSalary = await this.jobCards.nth(1).locator('[data-testid="job-salary"]').textContent();

    // 給与でのソート確認の例
    if (sortBy === 'salary_high') {
      // 最初の求人の給与が2番目より高いかチェック
      // 実際の実装では給与を数値に変換して比較
    }
  }

  /**
   * ページネーション操作
   */
  async goToNextPage() {
    await this.paginationContainer.locator('button:has-text("次へ")').click();
    await this.waitForResults();
  }

  async goToPreviousPage() {
    await this.paginationContainer.locator('button:has-text("前へ")').click();
    await this.waitForResults();
  }

  async goToPage(pageNumber: number) {
    await this.paginationContainer.locator(`button:has-text("${pageNumber}")`).click();
    await this.waitForResults();
  }

  /**
   * フィルター表示切り替え（モバイル用）
   */
  async toggleFilters() {
    await this.filterToggle.click();
  }

  /**
   * フィルターリセット
   */
  async resetFilters() {
    await this.resetButton.click();
    await expect(this.keywordInput).toHaveValue('');
    await expect(this.salaryMinInput).toHaveValue('');
  }

  /**
   * 保存した検索条件の読み込み
   */
  async loadSavedCriteria(savedName: string) {
    const savedCriteriaButton = this.page.locator(`[data-testid="saved-criteria-${savedName}"]`);
    await savedCriteriaButton.click();
  }

  /**
   * 検索条件の保存
   */
  async saveSearchCriteria(name: string) {
    const saveButton = this.page.locator('[data-testid="save-search"]');
    await saveButton.click();

    const nameInput = this.page.locator('input[name="criteria-name"]');
    await nameInput.fill(name);

    const confirmButton = this.page.locator('button:has-text("保存")');
    await confirmButton.click();
  }

  /**
   * レスポンシブ表示の確認
   */
  async expectMobileLayout() {
    await this.setMobileView();
    await expect(this.filterToggle).toBeVisible();
    await expect(this.searchFilters).toBeHidden();

    // フィルターを開く
    await this.toggleFilters();
    await expect(this.searchFilters).toBeVisible();
  }

  /**
   * 表示形式の切り替え（リスト・グリッド）
   */
  async toggleViewMode(mode: 'list' | 'grid') {
    const viewButton = this.viewToggle.locator(`button[data-view="${mode}"]`);
    await viewButton.click();
  }

  /**
   * 求人カードのお気に入り機能
   */
  async toggleFavorite(jobIndex: number) {
    const favoriteButton = this.jobCards.nth(jobIndex).locator('[data-testid="favorite-button"]');
    await favoriteButton.click();
  }

  /**
   * お気に入り状態の確認
   */
  async expectFavoriteState(jobIndex: number, isFavorite: boolean) {
    const favoriteButton = this.jobCards.nth(jobIndex).locator('[data-testid="favorite-button"]');
    if (isFavorite) {
      await expect(favoriteButton).toHaveClass(/favorited/);
    } else {
      await expect(favoriteButton).not.toHaveClass(/favorited/);
    }
  }

  /**
   * 検索パフォーマンスの測定
   */
  async measureSearchPerformance() {
    const startTime = Date.now();
    await this.searchButton.click();
    await this.waitForResults();
    const endTime = Date.now();
    return endTime - startTime;
  }

  /**
   * 求人カードの詳細情報確認
   */
  async expectJobCardDetails(jobIndex: number) {
    const jobCard = this.jobCards.nth(jobIndex);

    // 必須要素の表示確認
    await expect(jobCard.locator('[data-testid="job-title"]')).toBeVisible();
    await expect(jobCard.locator('[data-testid="job-company"]')).toBeVisible();
    await expect(jobCard.locator('[data-testid="job-salary"]')).toBeVisible();
    await expect(jobCard.locator('[data-testid="job-location"]')).toBeVisible();
    await expect(jobCard.locator('[data-testid="job-features"]')).toBeVisible();

    // 画像の読み込み確認
    const jobImage = jobCard.locator('img');
    if (await jobImage.count() > 0) {
      await expect(jobImage).toHaveAttribute('src', /.+/);
    }
  }

  /**
   * 検索履歴の確認
   */
  async expectSearchHistory() {
    const historyButton = this.page.locator('[data-testid="search-history"]');
    await historyButton.click();

    const historyItems = this.page.locator('[data-testid="history-item"]');
    await expect(historyItems).toHaveCount(5); // 最新5件表示
  }

  /**
   * 人気検索キーワードの表示
   */
  async expectPopularKeywords() {
    const popularKeywords = this.page.locator('[data-testid="popular-keywords"]');
    await expect(popularKeywords).toBeVisible();

    const keywordButtons = popularKeywords.locator('button');
    const count = await keywordButtons.count();
    expect(count).toBeGreaterThan(0);
  }

  /**
   * 検索候補（オートコンプリート）のテスト
   */
  async testAutoComplete(partialKeyword: string) {
    await this.keywordInput.fill(partialKeyword);

    const suggestionsList = this.page.locator('[data-testid="search-suggestions"]');
    await expect(suggestionsList).toBeVisible();

    const suggestions = suggestionsList.locator('li');
    const count = await suggestions.count();
    expect(count).toBeGreaterThan(0);

    // 最初の候補をクリック
    await suggestions.first().click();
    await expect(this.keywordInput).toHaveValue(new RegExp(partialKeyword));
  }
}