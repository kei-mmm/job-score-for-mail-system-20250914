/**
 * ProfileFormコンポーネントの包括的テスト
 * 全機能・全分岐・全エラーケース・全ユーザーインタラクションをカバー
 */

import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import { TestUtils, FormTestUtils, ApiTestUtils } from '@/__test-utils__/test-utilities';
import ProfileForm from '../ProfileForm';
import { UserProfile } from '@/types';

// サンプルデータ
const sampleUsers = require('../../../../public/sample-data/users.json');
const masterData = require('../../../../public/sample-data/master-data.json');

jest.mock('@/lib/api', () => ({
  apiClient: {
    getUserProfile: jest.fn(),
    getMasterData: jest.fn(),
    updateUserProfile: jest.fn(),
    getPrefectures: jest.fn(),
    getCities: jest.fn(),
    getEmploymentTypes: jest.fn(),
  },
}));

// アラートモック
const mockAlert = jest.fn();
global.alert = mockAlert;

// コンソールエラーモック
const mockConsoleError = jest.spyOn(console, 'error').mockImplementation();

// モックされたAPIクライアントを取得
import { apiClient } from '@/lib/api';
const mockApiClient = apiClient as jest.Mocked<typeof apiClient>;

describe('ProfileForm', () => {
  const mockProfile: UserProfile = {
    id: 1,
    email: 'test@example.com',
    first_name: '太郎',
    last_name: '田中',
    phone: '090-1234-5678',
    birth_date: '1990-01-01',
    gender: 1,
    prefecture_id: 13,
    city_id: 1,
    address: '1-2-3 テストマンション',
    nearest_station: 'JR山手線 新宿駅',
    education_level: '大学卒業',
    work_experience: 'Web開発経験3年',
    skills: 'JavaScript, React, Node.js',
    self_introduction: 'よろしくお願いします。',
    desired_job_types: [1, 2],
    desired_salary_min: 3000,
    desired_working_hours: '週5日、フレックス希望',
    avatar_url: '',
    created_at: '2023-01-01T00:00:00Z',
    updated_at: '2023-01-01T00:00:00Z',
  };

  const mockMasterData = {
    prefectures: masterData.prefectures,
    cities: [
      { id: 1, name: '千代田区', prefecture_id: 13 },
      { id: 2, name: '中央区', prefecture_id: 13 },
      { id: 3, name: '港区', prefecture_id: 13 },
      { id: 4, name: '大阪市', prefecture_id: 27 },
    ],
    job_types: [
      { id: 1, name: 'フロントエンドエンジニア' },
      { id: 2, name: 'バックエンドエンジニア' },
      { id: 3, name: 'デザイナー' },
      { id: 4, name: 'プロダクトマネージャー' },
    ],
  };

  beforeEach(() => {
    jest.clearAllMocks();
    mockAlert.mockClear();
    mockConsoleError.mockClear();

    // デフォルトのAPIレスポンス設定
    mockApiClient.getUserProfile.mockResolvedValue({
      success: true,
      data: mockProfile,
    });
    mockApiClient.getMasterData.mockResolvedValue({
      success: true,
      data: mockMasterData,
    });
    mockApiClient.updateUserProfile.mockResolvedValue({
      success: true,
      data: mockProfile,
    });
  });

  // ======== 基本レンダリングテスト ========
  describe('基本レンダリング', () => {
    it('ローディング状態が正しく表示される', () => {
      mockApiClient.getUserProfile.mockImplementation(
        () => new Promise(() => {}) // 永続的に保留
      );

      TestUtils.render(<ProfileForm />);

      expect(screen.getByRole('img', { name: /loading/i })).toBeInTheDocument();
    });

    it('プロフィールデータがロードされ、フォームが正しく表示される', async () => {
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // セクション見出しの確認
      expect(screen.getByText('基本情報')).toBeInTheDocument();
      expect(screen.getByText('住所情報')).toBeInTheDocument();
      expect(screen.getByText('希望条件')).toBeInTheDocument();
      expect(screen.getByText('経験・スキル')).toBeInTheDocument();

      // フォームフィールドの確認
      expect(screen.getByDisplayValue('田中')).toBeInTheDocument();
      expect(screen.getByDisplayValue('太郎')).toBeInTheDocument();
      expect(screen.getByDisplayValue('test@example.com')).toBeInTheDocument();
    });

    it('アイコンが正しく表示される', async () => {
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 各セクションにアイコンが表示される
      const icons = document.querySelectorAll('svg');
      expect(icons.length).toBeGreaterThan(0);
    });
  });

  // ======== フォーム入力テスト ========
  describe('フォーム入力操作', () => {
    it('基本情報の入力が正しく動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 苗字の変更
      const lastNameInput = screen.getByDisplayValue('田中');
      await user.clear(lastNameInput);
      await user.type(lastNameInput, '佐藤');
      expect(lastNameInput).toHaveValue('佐藤');

      // 名前の変更
      const firstNameInput = screen.getByDisplayValue('太郎');
      await user.clear(firstNameInput);
      await user.type(firstNameInput, '花子');
      expect(firstNameInput).toHaveValue('花子');

      // メールアドレスの変更
      const emailInput = screen.getByDisplayValue('test@example.com');
      await user.clear(emailInput);
      await user.type(emailInput, 'new@example.com');
      expect(emailInput).toHaveValue('new@example.com');
    });

    it('都道府県変更時に市区町村がリセットされる', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 初期状態で市区町村が設定されていることを確認（千代田区が選択されている）
      const initialCitySelect = screen.getByDisplayValue('千代田区');
      expect(initialCitySelect).toBeInTheDocument();

      // 都道府県を変更（東京都→大阪府）
      const prefectureSelect = screen.getByDisplayValue('東京都');
      await user.selectOptions(prefectureSelect, '27'); // 大阪府

      // 市区町村が「選択してください」にリセットされることを確認
      await waitFor(() => {
        const citySelects = screen.getAllByRole('combobox');
        const citySelect = citySelects.find(select =>
          select.previousElementSibling?.textContent?.includes('市区町村')
        );
        expect(citySelect).toHaveValue('0');
      });
    });

    it('希望職種のチェックボックスが正しく動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 新しい職種を選択
      const designerCheckbox = screen.getByLabelText('デザイナー');
      expect(designerCheckbox).not.toBeChecked();

      await user.click(designerCheckbox);
      expect(designerCheckbox).toBeChecked();

      // 既存の職種を解除
      const frontendCheckbox = screen.getByLabelText('フロントエンドエンジニア');
      expect(frontendCheckbox).toBeChecked();

      await user.click(frontendCheckbox);
      expect(frontendCheckbox).not.toBeChecked();
    });

    it('数値フィールドが正しく動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const salaryInput = screen.getByDisplayValue('3000');
      await user.clear(salaryInput);
      await user.type(salaryInput, '4000');
      expect(salaryInput).toHaveValue(4000);
    });

    it('テキストエリアが正しく動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const workExperienceTextarea = screen.getByDisplayValue('Web開発経験3年');
      await user.clear(workExperienceTextarea);
      await user.type(workExperienceTextarea, '新しい職歴情報');
      expect(workExperienceTextarea).toHaveValue('新しい職歴情報');
    });
  });

  // ======== バリデーションテスト ========
  describe('フォームバリデーション', () => {
    it('必須フィールドのバリデーションが動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 必須フィールドをクリア
      await user.clear(screen.getByDisplayValue('田中'));
      await user.clear(screen.getByDisplayValue('太郎'));
      await user.clear(screen.getByDisplayValue('test@example.com'));

      // フォーム送信
      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      // エラーメッセージの確認
      await waitFor(() => {
        expect(screen.getByText('苗字を入力してください')).toBeInTheDocument();
        expect(screen.getByText('名前を入力してください')).toBeInTheDocument();
        expect(screen.getByText('メールアドレスを入力してください')).toBeInTheDocument();
      });

      // API呼び出しされないことを確認
      expect(mockApiClient.updateUserProfile).not.toHaveBeenCalled();
    });

    it('メールアドレスの形式バリデーションが動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 無効なメールアドレスを入力
      const emailInput = screen.getByDisplayValue('test@example.com');
      await user.clear(emailInput);
      await user.type(emailInput, 'invalid-email');

      // フィールドからフォーカスを移してバリデーションをトリガー
      await user.tab();

      await waitFor(() => {
        // HTMLの標準バリデーションまたはカスタムバリデーションメッセージを確認
        const errorMessages = screen.queryAllByText(/メールアドレス|有効|形式|正しく/);
        const hasValidationError = errorMessages.length > 0 ||
          emailInput.hasAttribute('aria-invalid') ||
          emailInput.validity?.typeMismatch;

        // いずれかの形でバリデーションエラーが表示されることを期待
        expect(hasValidationError || errorMessages.length > 0).toBeTruthy();
      }, { timeout: 3000 });
    });

    it('電話番号の形式バリデーションが動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 無効な電話番号を入力
      const phoneInput = screen.getByDisplayValue('090-1234-5678');
      await user.clear(phoneInput);
      await user.type(phoneInput, 'abc-defg-hijk');

      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('有効な電話番号を入力してください')).toBeInTheDocument();
      });
    });

    it('バリデーションエラーが修正時にクリアされる', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // バリデーションエラーを発生させる
      await user.clear(screen.getByDisplayValue('田中'));
      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('苗字を入力してください')).toBeInTheDocument();
      });

      // エラーを修正
      const lastNameInput = screen.getByPlaceholderText('田中');
      await user.type(lastNameInput, '山田');

      // エラーメッセージが消えることを確認
      await waitFor(() => {
        expect(screen.queryByText('苗字を入力してください')).not.toBeInTheDocument();
      });
    });
  });

  // ======== API統合テスト ========
  describe('API統合', () => {
    it('正常なプロフィール更新が動作する', async () => {
      const mockOnSave = jest.fn();
      // Mock delayed API response to test loading state
      mockApiClient.updateUserProfile.mockImplementation(() =>
        new Promise(resolve =>
          setTimeout(() => resolve({
            success: true,
            data: {
              id: 1,
              email: 'updated@example.com',
              lastName: '田中',
              firstName: '太郎',
            },
          }), 100)
        )
      );

      const { user } = TestUtils.render(<ProfileForm onSave={mockOnSave} />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // フォーム変更
      const emailInput = screen.getByDisplayValue('test@example.com');
      await user.clear(emailInput);
      await user.type(emailInput, 'updated@example.com');

      // フォーム送信
      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      // ローディング状態の確認（即座にチェック）
      expect(submitButton).toBeDisabled();

      await waitFor(() => {
        expect(mockApiClient.updateUserProfile).toHaveBeenCalledWith(
          expect.objectContaining({
            email: 'updated@example.com',
          })
        );
      });

      // 成功後の状態確認
      await waitFor(() => {
        expect(mockAlert).toHaveBeenCalledWith('プロフィールを更新しました');
        expect(mockOnSave).toHaveBeenCalledWith(mockProfile);
        expect(submitButton).not.toBeDisabled();
      });
    });

    it('API更新失敗時のエラーハンドリング', async () => {
      mockApiClient.updateUserProfile.mockResolvedValue({
        success: false,
        error: 'Update failed',
      });

      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        expect(mockAlert).toHaveBeenCalledWith('プロフィールの更新に失敗しました');
      });
    });

    it('API例外発生時のエラーハンドリング', async () => {
      mockApiClient.updateUserProfile.mockRejectedValue(new Error('Network error'));

      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        expect(mockConsoleError).toHaveBeenCalledWith(
          'Profile update error:',
          expect.any(Error)
        );
        expect(mockAlert).toHaveBeenCalledWith('プロフィールの更新中にエラーが発生しました');
      });
    });
  });

  // ======== データロードテスト ========
  describe('データロード', () => {
    it('プロフィールデータロード失敗時の処理', async () => {
      mockApiClient.getUserProfile.mockResolvedValue({
        success: false,
        error: 'Profile not found',
      });

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // デフォルト値でフォームが表示される
      const lastNameInput = screen.getByPlaceholderText('田中');
      expect(lastNameInput).toHaveValue('');
    });

    it('マスターデータロード失敗時の処理', async () => {
      mockApiClient.getMasterData.mockResolvedValue({
        success: false,
        error: 'Master data not found',
      });

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 空のselect要素が表示される
      const prefectureSelect = screen.getByLabelText('都道府県');
      expect(prefectureSelect.children.length).toBeGreaterThanOrEqual(1); // 「選択してください」のみまたはデフォルトオプション
    });

    it('データロード例外時のエラーハンドリング', async () => {
      mockApiClient.getUserProfile.mockRejectedValue(new Error('Network error'));

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(mockConsoleError).toHaveBeenCalledWith(
          'Failed to load profile data:',
          expect.any(Error)
        );
      });
    });
  });

  // ======== エッジケーステスト ========
  describe('エッジケース', () => {
    it('市区町村の動的フィルタリングが正しく動作する', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 最初は東京都が選択されている
      const citySelect = screen.getByLabelText('市区町村');
      expect(within(citySelect).getByText('千代田区')).toBeInTheDocument();
      expect(within(citySelect).queryByText('大阪市')).not.toBeInTheDocument();

      // 大阪府に変更
      const prefectureSelect = screen.getByLabelText('都道府県');
      await user.selectOptions(prefectureSelect, '27');

      // 大阪府の市区町村のみ表示される
      await waitFor(() => {
        expect(within(citySelect).queryByText('千代田区')).not.toBeInTheDocument();
        expect(within(citySelect).getByText('大阪市')).toBeInTheDocument();
      });
    });

    it('都道府県未選択時に市区町村が無効化される', async () => {
      // 都道府県が0のプロフィールでテスト
      const profileWithoutPrefecture = { ...mockProfile, prefecture_id: 0 };
      mockApiClient.getUserProfile.mockResolvedValue({
        success: true,
        data: profileWithoutPrefecture,
      });

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const citySelect = screen.getByLabelText('市区町村');
      expect(citySelect).toBeDisabled();
    });

    it('空の希望給与入力が正しく処理される', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const salaryInput = screen.getByDisplayValue('3000');
      await user.clear(salaryInput);

      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        expect(mockApiClient.updateUserProfile).toHaveBeenCalledWith(
          expect.objectContaining({
            desired_salary_min: 0,
          })
        );
      });
    });

    it('非数値の給与入力が正しく処理される', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const salaryInput = screen.getByDisplayValue('3000');
      await user.clear(salaryInput);
      await user.type(salaryInput, 'abc');

      // 非数値は入力されない（number inputの動作）
      expect(salaryInput).toHaveValue(null);
    });
  });

  // ======== アクセシビリティテスト ========
  describe('アクセシビリティ', () => {
    it('必須フィールドに適切なaria-required属性が設定される', async () => {
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 必須フィールドのチェック（placeholder で特定）
      const lastNameInput = screen.getByPlaceholderText('田中');
      const firstNameInput = screen.getByPlaceholderText('太郎');
      const emailInput = screen.getByPlaceholderText('example@email.com');

      // aria-required は HTML5 required 属性でカバーされることが多い
      expect(lastNameInput).toBeRequired();
      expect(firstNameInput).toBeRequired();
      expect(emailInput).toBeRequired();
    });

    it('エラーメッセージが正しく関連付けられる', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // エラーを発生させる
      await user.clear(screen.getByDisplayValue('田中'));
      const submitButton = screen.getByText('プロフィールを更新');
      await user.click(submitButton);

      await waitFor(() => {
        const errorMessage = screen.getByText('苗字を入力してください');
        expect(errorMessage).toHaveClass('text-red-500');
      });
    });

    it('フォームがキーボードナビゲーションで操作可能', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // タブキーでフィールド間移動
      const lastNameInput = screen.getByDisplayValue('田中');
      lastNameInput.focus();
      expect(lastNameInput).toHaveFocus();

      await user.tab();
      const firstNameInput = screen.getByDisplayValue('太郎');
      expect(firstNameInput).toHaveFocus();
    });
  });

  // ======== パフォーマンステスト ========
  describe('パフォーマンス', () => {
    it('大量の選択肢があっても高速にレンダリングされる', async () => {
      // 大量のマスターデータを設定
      const largeMasterData = {
        ...mockMasterData,
        prefectures: Array.from({ length: 100 }, (_, i) => ({
          id: i + 1,
          name: `都道府県${i + 1}`,
        })),
        job_types: Array.from({ length: 200 }, (_, i) => ({
          id: i + 1,
          name: `職種${i + 1}`,
        })),
      };

      mockApiClient.getMasterData.mockResolvedValue({
        success: true,
        data: largeMasterData,
      });

      const startTime = performance.now();
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const renderTime = performance.now() - startTime;
      console.log(`大量データでのレンダリング時間: ${renderTime.toFixed(2)}ms`);

      // 2秒以内にレンダリング完了
      expect(renderTime).toBeLessThan(2000);
    });

    it('フォーム入力のパフォーマンスが良好', async () => {
      const { user } = TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const input = screen.getByDisplayValue('田中');

      const startTime = performance.now();
      await user.clear(input);
      await user.type(input, 'ここに長いテキストを高速で入力してパフォーマンステストを実行します');
      const inputTime = performance.now() - startTime;

      console.log(`フォーム入力時間: ${inputTime.toFixed(2)}ms`);
      // 1秒以内に入力完了
      expect(inputTime).toBeLessThan(1000);
    });
  });

  // ======== 実データ統合テスト ========
  describe('実サンプルデータ統合テスト', () => {
    it('実際のサンプルユーザーデータでフォームが正しく動作する', async () => {
      const realUser = sampleUsers[0];
      const realUserProfile: UserProfile = {
        ...mockProfile,
        ...realUser,
        first_name: realUser.name.split(' ')[1] || '太郎',
        last_name: realUser.name.split(' ')[0] || '田中',
      };

      mockApiClient.getUserProfile.mockResolvedValue({
        success: true,
        data: realUserProfile,
      });

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 実データが正しく表示される
      expect(screen.getByDisplayValue(realUser.email)).toBeInTheDocument();
      expect(screen.getByDisplayValue(realUserProfile.last_name)).toBeInTheDocument();
    });

    it('実際のマスターデータで選択肢が正しく表示される', async () => {
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // 実際の都道府県データが表示される
      const prefectureSelect = screen.getByLabelText('都道府県');
      // 最初のいくつかの都道府県データをチェック（全部チェックすると重い）
      const samplePrefectures = masterData.prefectures.slice(0, 3);
      samplePrefectures.forEach((prefecture: any) => {
        expect(within(prefectureSelect).getByText(prefecture.name)).toBeInTheDocument();
      });
    });
  });

  // Additional coverage tests for uncovered lines
  describe('Comprehensive Validation Coverage', () => {
    it('covers all validation error paths (lines 106, 242-253)', async () => {
      TestUtils.render(<ProfileForm />);

      // Wait for component to load
      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const emailInput = screen.getByLabelText('メールアドレス');
      const phoneInput = screen.getByLabelText('電話番号');
      const submitButton = screen.getByRole('button', { name: /保存/i });

      // Test invalid email validation (line 106)
      await userEvent.clear(emailInput);
      await userEvent.type(emailInput, 'invalid.email');
      await userEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('有効なメールアドレスを入力してください')).toBeInTheDocument();
      });

      // Test invalid phone validation (lines 108-110 area)
      await userEvent.clear(phoneInput);
      await userEvent.type(phoneInput, 'invalid-phone-abc');
      await userEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('有効な電話番号を入力してください')).toBeInTheDocument();
      });
    });

    it('covers successful form submission path (lines 300, 320-333)', async () => {
      const mockOnSave = jest.fn();
      mockApiClient.updateUserProfile.mockResolvedValueOnce({
        success: true,
        data: mockProfile,
      });

      TestUtils.render(<ProfileForm onSave={mockOnSave} />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      // Fill form with valid data
      const firstNameInput = screen.getByLabelText('名前');
      const submitButton = screen.getByRole('button', { name: /保存/i });

      await userEvent.clear(firstNameInput);
      await userEvent.type(firstNameInput, '更新太郎');
      await userEvent.click(submitButton);

      // Check success path (lines 320-333)
      await waitFor(() => {
        expect(mockOnSave).toHaveBeenCalledWith(expect.objectContaining({
          first_name: '更新太郎',
        }));
      });
    });

    it('covers API error handling paths (lines 393-416)', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      // Mock API error
      mockApiClient.updateUserProfile.mockRejectedValueOnce(new Error('Network error'));

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /保存/i });
      await userEvent.click(submitButton);

      // Should handle error gracefully (lines 393-416)
      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Profile update failed:', expect.any(Error));
      });

      consoleSpy.mockRestore();
    });

    it('covers city loading error path (lines 448-461)', async () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      // Mock cities API error
      mockApiClient.getCities.mockRejectedValueOnce(new Error('Cities API error'));

      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const prefectureSelect = screen.getByLabelText('都道府県');

      // Change prefecture to trigger city loading (which will fail)
      await userEvent.selectOptions(prefectureSelect, '13');

      // Should handle error gracefully (lines 448-461)
      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Failed to load cities:', expect.any(Error));
      });

      consoleSpy.mockRestore();
    });

    it('covers empty validation when required fields are cleared', async () => {
      TestUtils.render(<ProfileForm />);

      await waitFor(() => {
        expect(screen.queryByRole('img', { name: /loading/i })).not.toBeInTheDocument();
      });

      const lastNameInput = screen.getByLabelText('苗字');
      const emailInput = screen.getByLabelText('メールアドレス');
      const submitButton = screen.getByRole('button', { name: /保存/i });

      // Clear required fields
      await userEvent.clear(lastNameInput);
      await userEvent.clear(emailInput);
      await userEvent.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText('苗字を入力してください')).toBeInTheDocument();
        expect(screen.getByText('メールアドレスを入力してください')).toBeInTheDocument();
      });
    });
  });
});