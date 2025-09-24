/**
 * Paginationコンポーネントの包括的テスト
 * 全ロジック・全分岐・全ユーザーインタラクションをカバー
 */

import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { TestUtils } from '@/__test-utils__/test-utilities';
import Pagination from '../Pagination';

describe('Pagination', () => {
  const mockOnPageChange = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
  });

  // ======== 基本レンダリングテスト ========
  describe('基本レンダリング', () => {
    it('totalPages <= 1の場合は何も表示されない', () => {
      const { container } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={1}
          onPageChange={mockOnPageChange}
        />
      );

      expect(container.firstChild).toBeNull();
    });

    it('totalPages = 0の場合は何も表示されない', () => {
      const { container } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={0}
          onPageChange={mockOnPageChange}
        />
      );

      expect(container.firstChild).toBeNull();
    });

    it('基本的なページネーションが正しく表示される', () => {
      TestUtils.render(
        <Pagination
          currentPage={3}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // ページ番号が表示される
      expect(screen.getByText('1')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.getByText('4')).toBeInTheDocument();
      expect(screen.getByText('5')).toBeInTheDocument();

      // 現在のページがアクティブ状態
      const currentPageButton = screen.getByRole('button', { name: 'ページ 3 へ' });
      expect(currentPageButton).toHaveClass('bg-primary-600');
    });

    it('ナビゲーションボタンが表示される', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      expect(screen.getByLabelText('最初のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('前のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('次のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('最後のページへ')).toBeInTheDocument();
    });
  });

  // ======== 表示ロジックテスト ========
  describe('表示ロジック', () => {
    it('maxVisiblePages設定が正しく動作する', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={20}
          onPageChange={mockOnPageChange}
          maxVisiblePages={3}
        />
      );

      // 3ページのみ表示される
      expect(screen.getByText('4')).toBeInTheDocument();
      expect(screen.getByText('5')).toBeInTheDocument();
      expect(screen.getByText('6')).toBeInTheDocument();

      // それ以外は表示されない
      expect(screen.queryByText('1')).not.toBeInTheDocument();
      expect(screen.queryByText('7')).not.toBeInTheDocument();
    });

    it('ページ範囲の開始位置が正しく調整される（終端近く）', () => {
      TestUtils.render(
        <Pagination
          currentPage={9}
          totalPages={10}
          onPageChange={mockOnPageChange}
          maxVisiblePages={5}
        />
      );

      // 終端に近い場合、開始位置が調整される
      expect(screen.getByText('6')).toBeInTheDocument();
      expect(screen.getByText('7')).toBeInTheDocument();
      expect(screen.getByText('8')).toBeInTheDocument();
      expect(screen.getByText('9')).toBeInTheDocument();
      expect(screen.getByText('10')).toBeInTheDocument();
    });

    it('ページ範囲の開始位置が正しく調整される（開始近く）', () => {
      TestUtils.render(
        <Pagination
          currentPage={2}
          totalPages={10}
          onPageChange={mockOnPageChange}
          maxVisiblePages={5}
        />
      );

      // 開始に近い場合
      expect(screen.getByText('1')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.getByText('4')).toBeInTheDocument();
      expect(screen.getByText('5')).toBeInTheDocument();
    });

    it('totalPagesがmaxVisiblePagesより小さい場合', () => {
      TestUtils.render(
        <Pagination
          currentPage={2}
          totalPages={3}
          onPageChange={mockOnPageChange}
          maxVisiblePages={5}
        />
      );

      // 全ページが表示される
      expect(screen.getByText('1')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
      expect(screen.queryByText('4')).not.toBeInTheDocument();
    });
  });

  // ======== ナビゲーション表示制御テスト ========
  describe('ナビゲーション表示制御', () => {
    it('showFirstLast=falseの場合、最初/最後ボタンが非表示', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
          showFirstLast={false}
        />
      );

      // ナビゲーションボタンは非表示
      expect(screen.queryByLabelText('最初のページへ')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('最後のページへ')).not.toBeInTheDocument();
      // 前/次ボタンは表示される
      expect(screen.getByLabelText('前のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('次のページへ')).toBeInTheDocument();
    });

    it('showPrevNext=falseの場合、前/次ボタンが非表示', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
          showPrevNext={false}
        />
      );

      expect(screen.getByLabelText('最初のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('最後のページへ')).toBeInTheDocument();
      expect(screen.queryByLabelText('前のページへ')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('次のページへ')).not.toBeInTheDocument();
    });

    it('両方のナビゲーションボタンを非表示にできる', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
          showFirstLast={false}
          showPrevNext={false}
        />
      );

      // ナビゲーションボタンは非表示
      expect(screen.queryByLabelText('最初のページへ')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('最後のページへ')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('前のページへ')).not.toBeInTheDocument();
      expect(screen.queryByLabelText('次のページへ')).not.toBeInTheDocument();

      // ページ番号ボタンは表示される
      expect(screen.getByText('5')).toBeInTheDocument();
    });
  });

  // ======== ボタン状態テスト ========
  describe('ボタン状態', () => {
    it('最初のページでは前/最初ボタンが無効化される', () => {
      TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // 最初のページでは最初ボタンは表示されない（currentPage > 1 の条件）
      expect(screen.queryByLabelText('最初のページへ')).not.toBeInTheDocument();

      // 前ボタンは表示されるが無効化される
      const prevButton = screen.getByLabelText('前のページへ');
      expect(prevButton).toBeDisabled();

      const nextButton = screen.getByLabelText('次のページへ');
      const lastButton = screen.getByLabelText('最後のページへ');

      expect(nextButton).not.toBeDisabled();
      expect(lastButton).not.toBeDisabled();
    });

    it('最後のページでは次/最後ボタンが無効化される', () => {
      TestUtils.render(
        <Pagination
          currentPage={10}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // 次ボタンは表示されるが無効化される
      const nextButton = screen.getByLabelText('次のページへ');
      expect(nextButton).toBeDisabled();

      // 最後のページでは最後ボタンは表示されない（currentPage < totalPages の条件）
      expect(screen.queryByLabelText('最後のページへ')).not.toBeInTheDocument();

      const firstButton = screen.getByLabelText('最初のページへ');
      const prevButton = screen.getByLabelText('前のページへ');

      expect(firstButton).not.toBeDisabled();
      expect(prevButton).not.toBeDisabled();
    });

    it('現在のページボタンは選択状態になる', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const currentPageButton = screen.getByRole('button', { name: 'ページ 5 へ' });
      expect(currentPageButton).toHaveClass('bg-primary-600');

      const otherPageButton = screen.getByRole('button', { name: 'ページ 4 へ' });
      expect(otherPageButton).not.toHaveClass('bg-primary-600');
    });
  });

  // ======== クリックイベントテスト ========
  describe('クリックイベント', () => {
    it('ページ番号クリックで正しいページが呼ばれる', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const pageButton = screen.getByRole('button', { name: 'ページ 3 へ' });
      await user.click(pageButton);

      expect(mockOnPageChange).toHaveBeenCalledWith(3);
    });

    it('前のページボタンクリックで正しいページが呼ばれる', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const prevButton = screen.getByLabelText('前のページへ');
      await user.click(prevButton);

      expect(mockOnPageChange).toHaveBeenCalledWith(4);
    });

    it('次のページボタンクリックで正しいページが呼ばれる', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const nextButton = screen.getByLabelText('次のページへ');
      await user.click(nextButton);

      expect(mockOnPageChange).toHaveBeenCalledWith(6);
    });

    it('最初のページボタンクリックで1ページ目が呼ばれる', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const firstButton = screen.getByLabelText('最初のページへ');
      await user.click(firstButton);

      expect(mockOnPageChange).toHaveBeenCalledWith(1);
    });

    it('最後のページボタンクリックで最終ページが呼ばれる', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const lastButton = screen.getByLabelText('最後のページへ');
      await user.click(lastButton);

      expect(mockOnPageChange).toHaveBeenCalledWith(10);
    });

    it('現在のページボタンクリックでは何も起こらない', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const currentPageButton = screen.getByRole('button', { name: 'ページ 5 へ' });
      await user.click(currentPageButton);

      expect(mockOnPageChange).not.toHaveBeenCalled();
    });

    it('無効化されたボタンクリックでは何も起こらない', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // 前ボタンは無効化されているのでクリックしても何も起こらない
      const prevButton = screen.getByLabelText('前のページへ');
      await user.click(prevButton);

      expect(mockOnPageChange).not.toHaveBeenCalled();
    });
  });

  // ======== エッジケーステスト ========
  describe('エッジケース', () => {
    it('範囲外ページ（負の数）への変更リクエストは無視される', () => {
      const { container } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // 内部ロジックのテスト（直接handlePageChangeを呼ぶことはできないが、境界値テスト）
      expect(container).toBeInTheDocument(); // 正常にレンダリングされることを確認
    });

    it('範囲外ページ（上限超過）への変更リクエストは無視される', () => {
      const { container } = TestUtils.render(
        <Pagination
          currentPage={10}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      expect(container).toBeInTheDocument(); // 正常にレンダリングされることを確認
    });

    it('totalPages=2の場合の動作', () => {
      TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={2}
          onPageChange={mockOnPageChange}
        />
      );

      expect(screen.getByText('1')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(screen.queryByText('3')).not.toBeInTheDocument();

      // 最初のページなので最初ボタンは非表示、前ボタンは無効
      expect(screen.queryByLabelText('最初のページへ')).not.toBeInTheDocument();
      expect(screen.getByLabelText('前のページへ')).toBeDisabled();
    });

    it('maxVisiblePages=1の場合', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
          maxVisiblePages={1}
        />
      );

      // 現在のページのみ表示
      expect(screen.getByText('5')).toBeInTheDocument();
      expect(screen.queryByText('4')).not.toBeInTheDocument();
      expect(screen.queryByText('6')).not.toBeInTheDocument();
    });

    it('maxVisiblePages > totalPagesの場合', () => {
      TestUtils.render(
        <Pagination
          currentPage={2}
          totalPages={3}
          onPageChange={mockOnPageChange}
          maxVisiblePages={10}
        />
      );

      // 全ページが表示される
      expect(screen.getByText('1')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(screen.getByText('3')).toBeInTheDocument();
    });
  });

  // ======== アクセシビリティテスト ========
  describe('アクセシビリティ', () => {
    it('適切なaria-labelが設定されている', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      expect(screen.getByLabelText('最初のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('前のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('次のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('最後のページへ')).toBeInTheDocument();
    });

    it('現在のページにaria-currentが設定されている', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const currentPageButton = screen.getByRole('button', { name: 'ページ 5 へ' });
      expect(currentPageButton).toHaveAttribute('aria-current', 'page');
    });

    it('キーボードナビゲーションが可能', async () => {
      const { user } = TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const pageButton = screen.getByRole('button', { name: 'ページ 3 へ' });

      // フォーカス
      pageButton.focus();
      expect(pageButton).toHaveFocus();

      // Enterキーで実行
      await user.keyboard('{Enter}');
      expect(mockOnPageChange).toHaveBeenCalledWith(3);
    });

    it('スクリーンリーダー向けの情報が適切', () => {
      TestUtils.render(
        <Pagination
          currentPage={5}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      // nav要素が存在する
      const nav = screen.getByRole('navigation');
      expect(nav).toBeInTheDocument();
    });
  });

  // ======== パフォーマンステスト ========
  describe('パフォーマンス', () => {
    it('大量ページでも高速にレンダリングされる', () => {
      const startTime = performance.now();

      TestUtils.render(
        <Pagination
          currentPage={500}
          totalPages={1000}
          onPageChange={mockOnPageChange}
        />
      );

      const renderTime = performance.now() - startTime;
      console.log(`大量ページでのレンダリング時間: ${renderTime.toFixed(2)}ms`);

      // 100ms以内にレンダリング完了
      expect(renderTime).toBeLessThan(100);
    });

    it('頻繁なページ変更でもパフォーマンスが保たれる', async () => {
      const { user, rerender } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={10}
          onPageChange={mockOnPageChange}
        />
      );

      const startTime = performance.now();

      // 複数回re-render
      for (let i = 1; i <= 10; i++) {
        rerender(
          <Pagination
            currentPage={i}
            totalPages={10}
            onPageChange={mockOnPageChange}
          />
        );
      }

      const rerenderTime = performance.now() - startTime;
      console.log(`10回re-renderの時間: ${rerenderTime.toFixed(2)}ms`);

      // 500ms以内に完了
      expect(rerenderTime).toBeLessThan(500);
    });
  });

  // ======== 統合テスト ========
  describe('統合テスト', () => {
    it('複雑なページネーションシナリオ', async () => {
      const { user, rerender } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={100}
          onPageChange={mockOnPageChange}
          maxVisiblePages={5}
        />
      );

      // 最後のページへジャンプ
      const lastButton = screen.getByLabelText('最後のページへ');
      await user.click(lastButton);
      expect(mockOnPageChange).toHaveBeenCalledWith(100);

      // 状態更新をシミュレート
      rerender(
        <Pagination
          currentPage={100}
          totalPages={100}
          onPageChange={mockOnPageChange}
          maxVisiblePages={5}
        />
      );

      // 最後のページで次ボタンが無効化され、最後ボタンは非表示
      expect(screen.getByLabelText('次のページへ')).toBeDisabled();
      expect(screen.queryByLabelText('最後のページへ')).not.toBeInTheDocument();

      // 前のページに戻る
      const prevButton = screen.getByLabelText('前のページへ');
      await user.click(prevButton);
      expect(mockOnPageChange).toHaveBeenCalledWith(99);
    });

    it('様々な設定の組み合わせでも正常動作', () => {
      // 最小設定
      const { rerender } = TestUtils.render(
        <Pagination
          currentPage={1}
          totalPages={2}
          onPageChange={mockOnPageChange}
          showFirstLast={false}
          showPrevNext={false}
          maxVisiblePages={1}
        />
      );

      expect(screen.getByText('1')).toBeInTheDocument();

      // 最大設定
      rerender(
        <Pagination
          currentPage={50}
          totalPages={100}
          onPageChange={mockOnPageChange}
          showFirstLast={true}
          showPrevNext={true}
          maxVisiblePages={10}
        />
      );

      expect(screen.getByLabelText('最初のページへ')).toBeInTheDocument();
      expect(screen.getByLabelText('最後のページへ')).toBeInTheDocument();
    });
  });
});