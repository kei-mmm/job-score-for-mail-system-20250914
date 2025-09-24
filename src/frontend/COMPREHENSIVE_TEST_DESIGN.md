# フロントエンド包括的テスト設計書

## 現在のテスト網羅状況 (2025年1月時点)

### ✅ 完了済みテスト

#### **1. ユーティリティテスト**
- `src/lib/__tests__/utils.test.ts` - **97.45%カバレッジ** ✅
  - 日付フォーマット関数
  - 給与フォーマット関数
  - バリデーション関数
  - URL生成関数

#### **2. 認証コンポーネントテスト**
- `src/components/auth/__tests__/AuthGuard.test.tsx` - **100%カバレッジ** ✅
  - 認証状態管理
  - ルーティング保護
  - ローディング状態
  - エラーハンドリング

#### **3. レイアウトコンポーネントテスト**
- `src/components/layout/__tests__/Header.test.tsx` - **66.66%カバレッジ** ✅
  - ナビゲーション機能
  - レスポンシブ動作
  - モバイルメニュー
  - アクセシビリティ
- `src/components/layout/__tests__/Footer.test.tsx` - **100%カバレッジ** ✅
  - リンク構造
  - ソーシャルメディア
  - レスポンシブレイアウト
  - 年次更新

#### **4. 求人関連コンポーネントテスト**
- `src/components/jobs/__tests__/JobCard.test.tsx` - **100%カバレッジ** ✅
  - 求人情報表示
  - お気に入り機能
  - クリックハンドラー
  - 条件表示
- `src/components/jobs/__tests__/JobList.test.tsx` - **79.41%カバレッジ** ✅
  - リスト表示
  - ソート機能
  - ページネーション
  - ローディング状態
- `src/components/jobs/__tests__/JobDetail.test.tsx` - **88.15%カバレッジ** ✅
  - 詳細情報表示
  - 応募機能
  - お気に入り機能
  - エラーハンドリング
- `src/components/jobs/__tests__/SearchFilters.test.tsx` - **76%カバレッジ** ✅
  - フィルター機能
  - フォーム操作
  - マスタデータ
  - バリデーション

#### **5. ページレベルテスト**
- `src/app/__tests__/page.test.tsx` - **71.11%カバレッジ** ✅
  - ホームページ機能
  - ナビゲーション
  - 基本レイアウト

### ❌ 未完了・問題のあるテスト

#### **1. 認証フォームテスト - 緊急修正必要**
- `src/components/auth/__tests__/LoginForm.test.tsx` - **❌ テスト失敗**
  - エラー: `ReferenceError: Cannot access '_api' before initialization`
  - 原因: mockApiClientの初期化順序問題
- `src/components/auth/__tests__/RegisterForm.test.tsx` - **❌ テスト失敗**
  - エラー: 同上
  - 原因: 同上

#### **2. 未実装コンポーネントテスト**
- `src/components/common/__tests__/Button.test.tsx` - **未作成**
- `src/components/common/__tests__/LoadingSpinner.test.tsx` - **未作成**
- `src/components/common/__tests__/Modal.test.tsx` - **未作成**
- `src/components/common/__tests__/Pagination.test.tsx` - **未作成**
- `src/components/profile/__tests__/ProfileForm.test.tsx` - **未作成**

#### **3. ページレベルテスト（未実装）**
- `src/app/jobs/__tests__/page.test.tsx` - **未作成**
- `src/app/jobs/[id]/__tests__/page.test.tsx` - **未作成**
- `src/app/login/__tests__/page.test.tsx` - **未作成**
- `src/app/register/__tests__/page.test.tsx` - **未作成**
- `src/app/profile/__tests__/page.test.tsx` - **未作成**

#### **4. APIクライアントテスト**
- `src/lib/__tests__/api.test.ts` - **未作成**

### 現在のテストカバレッジ分析

#### **全体統計**
- **Statement Coverage**: 44.27% (目標: 90%+)
- **Branch Coverage**: 39.51% (目標: 85%+)
- **Function Coverage**: 39.26% (目標: 85%+)
- **Line Coverage**: 44.84% (目標: 90%+)

#### **カテゴリ別カバレッジ**
1. **ユーティリティ**: 97.45% ✅ (優秀)
2. **認証コンポーネント**: 29.45% ❌ (要改善)
3. **求人コンポーネント**: 84.61% ✅ (良好)
4. **レイアウトコンポーネント**: 71.42% ⚠️ (改善余地)
5. **共通コンポーネント**: 24.39% ❌ (要改善)
6. **プロフィールコンポーネント**: 0% ❌ (未実装)
7. **APIクライアント**: 0% ❌ (未実装)

---

## 緊急対応計画

### **Phase 1: 緊急修正 (優先度: 最高)**

#### 1.1 認証フォームテスト修正
```typescript
// 修正対象: LoginForm.test.tsx, RegisterForm.test.tsx
// 問題: mockApiClientの初期化順序
// 解決策: jestモックの順序を適切に修正
```

#### 1.2 テスト実行環境の安定化
- すべてのテストが正常に実行される状態を確保
- CI/CDパイプラインでのテスト成功率: 100%

### **Phase 2: 基礎コンポーネントテスト (優先度: 高)**

#### 2.1 共通コンポーネントテスト
- `Button.test.tsx`: ボタンの各バリアント、状態、イベント
- `LoadingSpinner.test.tsx`: ローディング表示、アニメーション
- `Modal.test.tsx`: モーダル開閉、フォーカス管理、アクセシビリティ
- `Pagination.test.tsx`: ページング機能、ナビゲーション

#### 2.2 ProfileFormテスト
- フォーム入力・検証
- ファイルアップロード
- API連携
- エラーハンドリング

### **Phase 3: APIとページレベルテスト (優先度: 中)**

#### 3.1 APIクライアントテスト
```typescript
// 新規作成: src/lib/__tests__/api.test.ts
// カバー範囲:
// - HTTP リクエスト/レスポンス
// - エラーハンドリング
// - 認証トークン管理
// - レート制限
```

#### 3.2 ページレベル統合テスト
- 求人検索ページ
- 求人詳細ページ
- ログイン/登録ページ
- プロフィールページ

### **Phase 4: E2Eテスト (優先度: 中)**

#### 4.1 クリティカルユーザーフロー
- ユーザー登録 → ログイン → 求人検索 → 応募
- プロフィール編集
- お気に入り管理

---

## テスト品質基準

### **カバレッジ目標**
- **最終目標**:
  - Statement: 95%+
  - Branch: 90%+
  - Function: 90%+
  - Line: 95%+

### **テスト種別別目標**
1. **ユニットテスト**: 各コンポーネント95%+
2. **統合テスト**: ページ機能90%+
3. **E2Eテスト**: クリティカルフロー100%

### **品質指標**
- テスト実行時間: 30秒以内
- テスト成功率: 100%
- フレーク率: 1%以下
- メンテナンス性: 高（DRY原則適用）

---

## 技術仕様

### **テストフレームワーク構成**
```typescript
// 主要技術スタック
- Jest: テストランナー・アサーション
- React Testing Library: コンポーネントテスト
- MSW: APIモック
- Playwright: E2Eテスト
- @testing-library/user-event: ユーザーインタラクション
```

### **モック戦略**
```typescript
// APIクライアントモック
- 共通モックファイル: __mocks__/api.ts
- テスト別カスタムモック
- MSWでのネットワークレベルモック

// 外部依存関係モック
- Next.js Navigation
- ローカルストレージ
- ファイルアップロード
```

### **テストデータ管理**
```typescript
// テストデータ戦略
- ファクトリーパターンでのテストデータ生成
- 固定データセット
- ランダムデータ生成（property-based testing）
```

---

## 実装スケジュール

### **Week 1: 緊急修正**
- Day 1-2: 認証フォームテスト修正
- Day 3-4: テスト環境安定化
- Day 5: Phase 1 完了確認

### **Week 2: 基礎コンポーネント**
- Day 1-2: Button, LoadingSpinner テスト
- Day 3-4: Modal, Pagination テスト
- Day 5: ProfileForm テスト開始

### **Week 3: 統合テスト**
- Day 1-2: ProfileForm テスト完了
- Day 3-4: APIクライアントテスト
- Day 5: ページレベルテスト開始

### **Week 4: E2E・最終調整**
- Day 1-3: E2Eテスト実装
- Day 4: カバレッジ最適化
- Day 5: ドキュメント整備・最終確認

---

## 継続的改善

### **メトリクス監視**
- 日次カバレッジレポート
- テスト実行時間監視
- フレーク率追跡
- コード品質指標

### **自動化**
- CI/CDでの自動テスト実行
- カバレッジレポート自動生成
- 品質ゲートでのビルド停止
- 定期的なE2Eテスト実行

### **チーム運用**
- コードレビューでのテスト品質確認
- 新機能開発時のテストファースト
- リファクタリング時のテスト保守
- パフォーマンス最適化

---

## 付録

### **よくある問題と解決策**
1. **mock初期化エラー** → モック定義順序の見直し
2. **非同期テストの不安定性** → waitFor/act の適切な使用
3. **テスト間の状態汚染** → beforeEach/afterEach での清浄化
4. **大きなコンポーネントのテスト** → 適切な分割とモック

### **推奨テストパターン**
- AAA パターン (Arrange, Act, Assert)
- Given-When-Then
- Red-Green-Refactor (TDD)
- 境界値テスト
- エラーケーステスト

---

**最終更新**: 2025年1月18日
**次回レビュー予定**: 2025年1月25日
**担当**: フロントエンド開発チーム