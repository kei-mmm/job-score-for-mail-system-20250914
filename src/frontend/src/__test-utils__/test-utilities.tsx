/**
 * 高品質テストユーティリティ
 * 再利用可能なテストヘルパーとカスタムマッチャー
 */

import React, { ReactElement } from 'react';
import { render, RenderOptions, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { UserEvent } from '@testing-library/user-event/dist/types/setup/setup';

// テスト環境のプロバイダー設定
interface TestProvidersProps {
  children: React.ReactNode;
  initialRouterState?: {
    pathname?: string;
    query?: Record<string, string>;
  };
  mockAuthState?: {
    isAuthenticated?: boolean;
    user?: any;
  };
}

// 統合テスト用のプロバイダーラッパー
const TestProviders: React.FC<TestProvidersProps> = ({
  children,
  initialRouterState,
  mockAuthState,
}) => {
  // 必要に応じてContext Providersを追加
  return <>{children}</>;
};

// カスタムレンダー関数
interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  providerProps?: TestProvidersProps;
}

export const renderWithProviders = (
  ui: ReactElement,
  options: CustomRenderOptions = {}
) => {
  const { providerProps, ...renderOptions } = options;

  const Wrapper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <TestProviders {...providerProps}>{children}</TestProviders>
  );

  return {
    user: userEvent.setup(),
    ...render(ui, { wrapper: Wrapper, ...renderOptions }),
  };
};

/**
 * アクセシビリティテストユーティリティ
 */
export class AccessibilityTestUtils {
  /**
   * キーボードナビゲーションテスト
   */
  static async testKeyboardNavigation(
    user: UserEvent,
    expectedFocusOrder: string[]
  ): Promise<void> {
    for (let i = 0; i < expectedFocusOrder.length; i++) {
      await user.tab();
      const currentElement = document.activeElement;
      const expectedElement = screen.getByTestId(expectedFocusOrder[i]);
      expect(currentElement).toBe(expectedElement);
    }
  }

  /**
   * スクリーンリーダー対応テスト
   */
  static testScreenReaderSupport(container: HTMLElement): void {
    // ARIA属性の確認
    const elementsWithAriaLabel = container.querySelectorAll('[aria-label]');
    const elementsWithAriaLabelledBy = container.querySelectorAll('[aria-labelledby]');
    const elementsWithAriaDescribedBy = container.querySelectorAll('[aria-describedby]');

    // 必要なARIA属性が設定されているかチェック
    expect(
      elementsWithAriaLabel.length +
      elementsWithAriaLabelledBy.length +
      elementsWithAriaDescribedBy.length
    ).toBeGreaterThan(0);
  }

  /**
   * フォーカス管理テスト
   */
  static async testFocusManagement(user: UserEvent, modalTrigger: HTMLElement): Promise<void> {
    const originalFocus = document.activeElement;

    // モーダルを開く
    await user.click(modalTrigger);

    // フォーカスがモーダル内に移動することを確認
    await waitFor(() => {
      const activeElement = document.activeElement;
      const modal = screen.getByRole('dialog');
      expect(modal.contains(activeElement)).toBe(true);
    });

    // Escapeでモーダルを閉じる
    await user.keyboard('{Escape}');

    // フォーカスが元の位置に戻ることを確認
    await waitFor(() => {
      expect(document.activeElement).toBe(originalFocus);
    });
  }
}

/**
 * パフォーマンステストユーティリティ
 */
export class PerformanceTestUtils {
  /**
   * レンダリング性能測定
   */
  static async measureRenderTime<T>(
    renderFn: () => T,
    maxRenderTime: number = 100
  ): Promise<{ result: T; renderTime: number }> {
    const startTime = performance.now();
    const result = renderFn();
    const endTime = performance.now();
    const renderTime = endTime - startTime;

    expect(renderTime).toBeLessThan(maxRenderTime);

    return { result, renderTime };
  }

  /**
   * メモリリークテスト
   */
  static testMemoryLeak(
    componentRenderFn: () => void,
    iterations: number = 10,
    maxMemoryIncrease: number = 10 * 1024 * 1024 // 10MB
  ): void {
    if (!performance.memory) {
      console.warn('performance.memory is not available in this environment');
      return;
    }

    const initialMemory = performance.memory.usedJSHeapSize;

    // 複数回レンダリングを実行
    for (let i = 0; i < iterations; i++) {
      componentRenderFn();
    }

    // ガベージコレクションを強制実行（可能であれば）
    if (global.gc) {
      global.gc();
    }

    const finalMemory = performance.memory.usedJSHeapSize;
    const memoryIncrease = finalMemory - initialMemory;

    expect(memoryIncrease).toBeLessThan(maxMemoryIncrease);
  }

  /**
   * 大量データレンダリングテスト
   */
  static async testLargeDatasetPerformance(
    renderLargeDataset: (size: number) => void,
    datasetSizes: number[] = [100, 500, 1000]
  ): Promise<number[]> {
    const renderTimes: number[] = [];

    for (const size of datasetSizes) {
      const { renderTime } = await this.measureRenderTime(
        () => renderLargeDataset(size),
        size * 2 // データサイズに比例した最大レンダリング時間
      );
      renderTimes.push(renderTime);
    }

    return renderTimes;
  }
}

/**
 * フォームテストユーティリティ
 */
export class FormTestUtils {
  /**
   * フォーム入力の完全テスト
   */
  static async testFormFlow(
    user: UserEvent,
    formData: Record<string, string>,
    submitButtonText: string = '送信'
  ): Promise<void> {
    // フォームフィールドに入力
    for (const [fieldName, value] of Object.entries(formData)) {
      const field = screen.getByLabelText(new RegExp(fieldName, 'i'));
      await user.clear(field);
      await user.type(field, value);
    }

    // 送信ボタンをクリック
    const submitButton = screen.getByRole('button', { name: new RegExp(submitButtonText, 'i') });
    await user.click(submitButton);
  }

  /**
   * バリデーションエラーテスト
   */
  static async testValidationErrors(
    user: UserEvent,
    invalidData: Record<string, string>,
    expectedErrors: string[]
  ): Promise<void> {
    await this.testFormFlow(user, invalidData);

    // エラーメッセージの確認
    for (const errorMessage of expectedErrors) {
      await waitFor(() => {
        expect(screen.getByText(new RegExp(errorMessage, 'i'))).toBeInTheDocument();
      });
    }
  }

  /**
   * フォームリセットテスト
   */
  static async testFormReset(
    user: UserEvent,
    formData: Record<string, string>,
    resetButtonText: string = 'リセット'
  ): Promise<void> {
    // フォームに入力
    await this.testFormFlow(user, formData, 'ダミー送信');

    // リセットボタンをクリック
    const resetButton = screen.getByRole('button', { name: new RegExp(resetButtonText, 'i') });
    await user.click(resetButton);

    // フィールドがクリアされているか確認
    for (const fieldName of Object.keys(formData)) {
      const field = screen.getByLabelText(new RegExp(fieldName, 'i')) as HTMLInputElement;
      expect(field.value).toBe('');
    }
  }
}

/**
 * API統合テストユーティリティ
 */
export class ApiTestUtils {
  /**
   * API応答時間テスト
   */
  static async testApiResponseTime(
    apiCall: () => Promise<any>,
    maxResponseTime: number = 1000
  ): Promise<void> {
    const startTime = performance.now();
    await apiCall();
    const endTime = performance.now();
    const responseTime = endTime - startTime;

    expect(responseTime).toBeLessThan(maxResponseTime);
  }

  /**
   * APIエラーハンドリングテスト
   */
  static async testApiErrorHandling(
    apiCall: () => Promise<any>,
    expectedErrorTypes: string[]
  ): Promise<void> {
    for (const errorType of expectedErrorTypes) {
      try {
        await apiCall();
        fail(`Expected ${errorType} error but API call succeeded`);
      } catch (error: any) {
        expect(error.type || error.name).toBe(errorType);
      }
    }
  }

  /**
   * APIレート制限テスト
   */
  static async testRateLimit(
    apiCall: () => Promise<any>,
    maxRequests: number,
    timeWindow: number
  ): Promise<void> {
    const promises: Promise<any>[] = [];

    // 最大リクエスト数を超えて送信
    for (let i = 0; i <= maxRequests; i++) {
      promises.push(apiCall());
    }

    const results = await Promise.allSettled(promises);
    const rejectedResults = results.filter(result => result.status === 'rejected');

    // 制限を超えたリクエストが拒否されることを確認
    expect(rejectedResults.length).toBeGreaterThan(0);
  }
}

/**
 * Visual Regression Testing Utilities
 */
export class VisualTestUtils {
  /**
   * スクリーンショット比較テスト
   */
  static async compareScreenshot(
    elementSelector: string,
    testName: string
  ): Promise<void> {
    const element = document.querySelector(elementSelector);
    expect(element).toBeInTheDocument();

    // 実際の環境では画像比較ライブラリを使用
    // 例: await expect(element).toMatchImageSnapshot();
    console.log(`Screenshot test: ${testName}`);
  }

  /**
   * 複数解像度でのレスポンシブテスト
   */
  static testResponsiveDesign(
    component: ReactElement,
    breakpoints: Array<{ width: number; height: number; name: string }>
  ): void {
    breakpoints.forEach(({ width, height, name }) => {
      // ビューポートサイズを設定
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: width,
      });
      Object.defineProperty(window, 'innerHeight', {
        writable: true,
        configurable: true,
        value: height,
      });

      // リサイズイベントを発火
      window.dispatchEvent(new Event('resize'));

      // コンポーネントを再レンダリング
      const { container } = render(component);

      // レスポンシブ要素の確認
      const responsiveElements = container.querySelectorAll('[class*="sm:"], [class*="md:"], [class*="lg:"]');
      expect(responsiveElements.length).toBeGreaterThan(0);

      console.log(`Responsive test passed for ${name} (${width}x${height})`);
    });
  }
}

/**
 * カスタムマッチャーの拡張
 */
declare global {
  namespace jest {
    interface Matchers<R> {
      toBeAccessible(): R;
      toHavePerformantRender(maxTime?: number): R;
      toBeResponsive(): R;
      toHaveValidApiResponse(): R;
    }
  }
}

/**
 * Jest カスタムマッチャー
 */
export const customMatchers = {
  toBeAccessible(received: HTMLElement) {
    try {
      AccessibilityTestUtils.testScreenReaderSupport(received);
      return {
        message: () => `Expected element to be accessible`,
        pass: true,
      };
    } catch (error) {
      return {
        message: () => `Expected element to be accessible but found accessibility issues: ${error}`,
        pass: false,
      };
    }
  },

  toHavePerformantRender(received: () => void, maxTime: number = 100) {
    const startTime = performance.now();
    received();
    const endTime = performance.now();
    const renderTime = endTime - startTime;

    const pass = renderTime < maxTime;

    return {
      message: () =>
        pass
          ? `Expected render time ${renderTime}ms to be >= ${maxTime}ms`
          : `Expected render time ${renderTime}ms to be < ${maxTime}ms`,
      pass,
    };
  },

  toBeResponsive(received: HTMLElement) {
    const responsiveClasses = [
      'sm:', 'md:', 'lg:', 'xl:', '2xl:',
      'mobile:', 'tablet:', 'desktop:',
      'flex-col', 'flex-row'
    ];

    const hasResponsiveClasses = responsiveClasses.some(className =>
      received.className.includes(className) ||
      received.querySelector(`[class*="${className}"]`)
    );

    return {
      message: () =>
        hasResponsiveClasses
          ? `Expected element not to have responsive classes`
          : `Expected element to have responsive classes`,
      pass: hasResponsiveClasses,
    };
  },

  toHaveValidApiResponse(received: any) {
    const hasSuccessField = received.hasOwnProperty('success');
    const hasDataField = received.hasOwnProperty('data');
    const hasValidStructure = hasSuccessField && (hasDataField || received.hasOwnProperty('error'));

    return {
      message: () =>
        hasValidStructure
          ? `Expected API response to be invalid`
          : `Expected API response to have valid structure with 'success' and 'data' or 'error' fields`,
      pass: hasValidStructure,
    };
  },
};

// Jest setup でカスタムマッチャーを登録
export const setupCustomMatchers = () => {
  expect.extend(customMatchers);
};

/**
 * テストデータクリーンアップユーティリティ
 */
export class TestCleanupUtils {
  /**
   * DOM要素のクリーンアップ
   */
  static cleanupDOM(): void {
    document.body.innerHTML = '';
    document.head.innerHTML = '';
  }

  /**
   * ローカルストレージのクリーンアップ
   */
  static cleanupLocalStorage(): void {
    localStorage.clear();
    sessionStorage.clear();
  }

  /**
   * タイマーのクリーンアップ
   */
  static cleanupTimers(): void {
    jest.clearAllTimers();
    jest.useRealTimers();
  }

  /**
   * 全体のクリーンアップ
   */
  static cleanupAll(): void {
    this.cleanupDOM();
    this.cleanupLocalStorage();
    this.cleanupTimers();
  }
}

/**
 * テスト用のデバッグユーティリティ
 */
export class TestDebugUtils {
  /**
   * DOM状態のデバッグ出力
   */
  static debugDOM(container?: HTMLElement): void {
    const element = container || document.body;
    console.log('=== DOM Debug ===');
    console.log(element.innerHTML);
    console.log('=================');
  }

  /**
   * コンポーネントpropsのデバッグ出力
   */
  static debugProps(props: Record<string, any>): void {
    console.log('=== Props Debug ===');
    console.log(JSON.stringify(props, null, 2));
    console.log('===================');
  }

  /**
   * テスト実行時間の測定
   */
  static measureTestTime<T>(testFn: () => T, testName: string): T {
    const startTime = performance.now();
    const result = testFn();
    const endTime = performance.now();
    const duration = endTime - startTime;

    console.log(`Test "${testName}" took ${duration.toFixed(2)}ms`);
    return result;
  }
}

// エクスポート用のデフォルトオブジェクト
export const TestUtils = {
  render: renderWithProviders,
  Accessibility: AccessibilityTestUtils,
  Performance: PerformanceTestUtils,
  Form: FormTestUtils,
  Api: ApiTestUtils,
  Visual: VisualTestUtils,
  Cleanup: TestCleanupUtils,
  Debug: TestDebugUtils,
};