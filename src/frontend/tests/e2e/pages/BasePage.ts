import { Page, Locator } from '@playwright/test';

/**
 * ベースページクラス
 * 全ページ共通の機能を提供
 */
export class BasePage {
  readonly page: Page;
  readonly header: Locator;
  readonly footer: Locator;
  readonly loadingSpinner: Locator;
  readonly errorMessage: Locator;
  readonly successMessage: Locator;

  constructor(page: Page) {
    this.page = page;
    this.header = page.locator('header');
    this.footer = page.locator('footer');
    this.loadingSpinner = page.locator('[data-testid="loading"]');
    this.errorMessage = page.locator('[data-testid="error-message"]');
    this.successMessage = page.locator('[data-testid="success-message"]');
  }

  /**
   * ページの読み込み完了を待機
   */
  async waitForLoad() {
    await this.page.waitForLoadState('networkidle');
    await this.loadingSpinner.waitFor({ state: 'hidden', timeout: 10000 });
  }

  /**
   * エラーメッセージの表示確認
   */
  async waitForError(timeout: number = 5000) {
    await this.errorMessage.waitFor({ state: 'visible', timeout });
  }

  /**
   * 成功メッセージの表示確認
   */
  async waitForSuccess(timeout: number = 5000) {
    await this.successMessage.waitFor({ state: 'visible', timeout });
  }

  /**
   * ページタイトルの確認
   */
  async expectTitle(title: string) {
    await this.page.waitForFunction(
      (expectedTitle) => document.title.includes(expectedTitle),
      title
    );
  }

  /**
   * URLの確認
   */
  async expectURL(urlPattern: string | RegExp) {
    await this.page.waitForURL(urlPattern);
  }

  /**
   * レスポンシブ表示の確認
   */
  async setMobileView() {
    await this.page.setViewportSize({ width: 375, height: 667 });
  }

  async setTabletView() {
    await this.page.setViewportSize({ width: 768, height: 1024 });
  }

  async setDesktopView() {
    await this.page.setViewportSize({ width: 1280, height: 720 });
  }

  /**
   * スクリーンショット撮影
   */
  async screenshot(name: string) {
    await this.page.screenshot({
      path: `test-results/screenshots/${name}.png`,
      fullPage: true
    });
  }

  /**
   * アニメーション無効化（安定したテストのため）
   */
  async disableAnimations() {
    await this.page.addStyleTag({
      content: `
        *, *::before, *::after {
          animation-duration: 0s !important;
          animation-delay: 0s !important;
          transition-duration: 0s !important;
          transition-delay: 0s !important;
        }
      `
    });
  }
}