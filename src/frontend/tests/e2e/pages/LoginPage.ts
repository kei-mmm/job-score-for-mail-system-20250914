import { Page, Locator, expect } from '@playwright/test';
import { BasePage } from './BasePage';

/**
 * ログインページオブジェクト
 */
export class LoginPage extends BasePage {
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly loginButton: Locator;
  readonly registerLink: Locator;
  readonly forgotPasswordLink: Locator;
  readonly rememberMeCheckbox: Locator;
  readonly showPasswordButton: Locator;

  constructor(page: Page) {
    super(page);
    this.emailInput = page.locator('input[name="email"]');
    this.passwordInput = page.locator('input[name="password"]');
    this.loginButton = page.locator('button[type="submit"]');
    this.registerLink = page.locator('a[href="/register"]');
    this.forgotPasswordLink = page.locator('a[href="/forgot-password"]');
    this.rememberMeCheckbox = page.locator('input[name="remember"]');
    this.showPasswordButton = page.locator('[data-testid="show-password"]');
  }

  /**
   * ログインページに移動
   */
  async goto() {
    await this.page.goto('/login');
    await this.waitForLoad();
  }

  /**
   * ログイン実行
   */
  async login(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.loginButton.click();
  }

  /**
   * ログイン成功の確認
   */
  async expectLoginSuccess() {
    await this.expectURL('/dashboard');
    await expect(this.page.locator('[data-testid="user-menu"]')).toBeVisible();
  }

  /**
   * ログインエラーメッセージの確認
   */
  async expectLoginError(message?: string) {
    await this.waitForError();
    if (message) {
      await expect(this.errorMessage).toContainText(message);
    }
  }

  /**
   * フォームバリデーションエラーの確認
   */
  async expectValidationError(field: 'email' | 'password', message: string) {
    const errorLocator = this.page.locator(`[data-testid="${field}-error"]`);
    await expect(errorLocator).toBeVisible();
    await expect(errorLocator).toContainText(message);
  }

  /**
   * パスワード表示切り替え
   */
  async togglePasswordVisibility() {
    await this.showPasswordButton.click();
  }

  /**
   * パスワード表示状態の確認
   */
  async expectPasswordVisible() {
    await expect(this.passwordInput).toHaveAttribute('type', 'text');
  }

  /**
   * パスワード非表示状態の確認
   */
  async expectPasswordHidden() {
    await expect(this.passwordInput).toHaveAttribute('type', 'password');
  }

  /**
   * 新規登録画面への遷移
   */
  async navigateToRegister() {
    await this.registerLink.click();
    await this.expectURL('/register');
  }

  /**
   * パスワードリセット画面への遷移
   */
  async navigateToForgotPassword() {
    await this.forgotPasswordLink.click();
    await this.expectURL('/forgot-password');
  }

  /**
   * Remember Me チェックボックスの操作
   */
  async checkRememberMe() {
    await this.rememberMeCheckbox.check();
  }

  /**
   * フォームの自動入力テスト
   */
  async expectFormAutofill(email: string) {
    await expect(this.emailInput).toHaveValue(email);
  }

  /**
   * ローディング状態の確認
   */
  async expectLoginInProgress() {
    await expect(this.loginButton).toBeDisabled();
    await expect(this.loginButton).toContainText('ログイン中...');
  }

  /**
   * アクセシビリティチェック
   */
  async checkAccessibility() {
    // フォーカス順序の確認
    await this.page.keyboard.press('Tab');
    await expect(this.emailInput).toBeFocused();

    await this.page.keyboard.press('Tab');
    await expect(this.passwordInput).toBeFocused();

    await this.page.keyboard.press('Tab');
    await expect(this.loginButton).toBeFocused();
  }

  /**
   * キーボードナビゲーションテスト
   */
  async loginWithKeyboard(email: string, password: string) {
    await this.emailInput.focus();
    await this.emailInput.fill(email);
    await this.page.keyboard.press('Tab');
    await this.passwordInput.fill(password);
    await this.page.keyboard.press('Enter');
  }

  /**
   * レスポンシブデザインの確認
   */
  async expectMobileLayout() {
    await this.setMobileView();
    await expect(this.page.locator('.login-form')).toHaveClass(/mobile/);
    await expect(this.loginButton).toHaveCSS('width', '100%');
  }

  /**
   * パスワード強度インジケーターの確認（登録画面用）
   */
  async expectPasswordStrengthIndicator() {
    const strengthIndicator = this.page.locator('[data-testid="password-strength"]');
    await expect(strengthIndicator).toBeVisible();
  }
}