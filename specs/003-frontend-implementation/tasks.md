# Frontend Implementation Tasks

## 📊 現在の実装状況

### ✅ 完了済み
- ホームページ (page.tsx) - 完全実装済み
- 型定義 (types/index.ts) - 完全実装済み
- API クライアント (lib/api.ts) - 完全実装済み
- 基本的なテスト設定とモック
- Tailwind CSS 設定
- Next.js 設定

### ❌ 未実装（空ディレクトリのみ）
- 全てのコンポーネント（components/）
- 全てのページ（pages/）
- カスタムフック（hooks/）
- スタイル（styles/）
- ユーティリティ（utils/）

---

## 🚨 緊急度: 高 - 基本機能実装

### 1. 認証システム
- [ ] **ログインページ** (`app/login/page.tsx`)
  - ログインフォーム
  - バリデーション
  - エラーハンドリング
  - リダイレクト処理

- [ ] **新規登録ページ** (`app/register/page.tsx`)
  - 登録フォーム
  - 年齢・性別選択
  - バリデーション
  - 利用規約同意

- [ ] **認証コンポーネント**
  - `components/auth/LoginForm.tsx`
  - `components/auth/RegisterForm.tsx`
  - `components/auth/AuthGuard.tsx` - ログイン必須ページ保護

### 2. 求人検索・一覧
- [ ] **求人検索ページ** (`app/jobs/page.tsx`)
  - 検索フィルター
  - 求人一覧表示
  - ページネーション
  - ソート機能

- [ ] **求人詳細ページ** (`app/jobs/[id]/page.tsx`)
  - 求人詳細情報表示
  - 応募ボタン
  - お気に入り機能
  - 関連求人表示

- [ ] **検索コンポーネント**
  - `components/jobs/SearchFilters.tsx` - 検索フィルター
  - `components/jobs/JobCard.tsx` - 求人カード
  - `components/jobs/JobList.tsx` - 求人一覧
  - `components/jobs/JobDetail.tsx` - 求人詳細

### 3. ユーザープロフィール
- [ ] **プロフィールページ** (`app/profile/page.tsx`)
  - プロフィール表示・編集
  - 応募履歴
  - お気に入り求人

- [ ] **プロフィールコンポーネント**
  - `components/profile/ProfileForm.tsx`
  - `components/profile/ApplicationHistory.tsx`
  - `components/profile/FavoriteJobs.tsx`

---

## 🔧 優先度: 中 - レイアウト・共通コンポーネント

### 4. レイアウトシステム
- [ ] **ヘッダー** (`components/layout/Header.tsx`)
  - ナビゲーション
  - ユーザーメニュー
  - レスポンシブ対応

- [ ] **フッター** (`components/layout/Footer.tsx`)
  - リンク集
  - 企業情報

- [ ] **サイドバー** (`components/layout/Sidebar.tsx`)
  - フィルター用サイドバー
  - ナビゲーション

### 5. 共通コンポーネント
- [ ] **UI基本コンポーネント**
  - `components/common/Button.tsx`
  - `components/common/Input.tsx`
  - `components/common/Select.tsx`
  - `components/common/Modal.tsx`
  - `components/common/Toast.tsx`
  - `components/common/Loading.tsx`
  - `components/common/Pagination.tsx`

- [ ] **フォームコンポーネント**
  - `components/forms/FormField.tsx`
  - `components/forms/SearchForm.tsx`
  - `components/forms/ContactForm.tsx`

### 6. カスタムフック
- [ ] **認証フック** (`hooks/useAuth.ts`)
  - ログイン状態管理
  - ユーザー情報取得

- [ ] **API呼び出しフック**
  - `hooks/useJobs.ts` - 求人データ管理
  - `hooks/useProfile.ts` - プロフィール管理
  - `hooks/useMasterData.ts` - マスターデータ管理

- [ ] **UI状態フック**
  - `hooks/useModal.ts` - モーダル管理
  - `hooks/useToast.ts` - 通知管理
  - `hooks/usePagination.ts` - ページネーション

---

## 📋 優先度: 低 - 管理者機能・高度な機能

### 7. 管理者画面
- [ ] **ダッシュボード** (`app/admin/page.tsx`)
  - 統計情報表示
  - システム状況監視

- [ ] **求人管理** (`app/admin/jobs/page.tsx`)
  - 求人一覧・編集・削除
  - バッチ処理状況

- [ ] **ユーザー管理** (`app/admin/users/page.tsx`)
  - ユーザー一覧・詳細
  - アクション履歴

### 8. その他のページ
- [ ] **会社概要** (`app/about/page.tsx`)
- [ ] **お問い合わせ** (`app/contact/page.tsx`)
- [ ] **ヘルプ・FAQ** (`app/help/page.tsx`)
- [ ] **利用規約** (`app/terms/page.tsx`)
- [ ] **プライバシーポリシー** (`app/privacy/page.tsx`)

### 9. 高度な機能
- [ ] **リアルタイム通知**
  - WebSocket接続
  - プッシュ通知

- [ ] **PWA対応**
  - Service Worker
  - オフライン対応

- [ ] **多言語対応**
  - i18n設定
  - 翻訳ファイル

---

## 🎨 スタイリング・デザインシステム

### 10. CSS・スタイリング
- [ ] **カスタムスタイル** (`src/styles/`)
  - `globals.css` の拡張
  - コンポーネント専用CSS
  - レスポンシブデザイン調整

- [ ] **Tailwind設定**
  - カスタムカラーパレット
  - タイポグラフィ設定
  - コンポーネントクラス

---

## 🧪 テスト実装

### 11. コンポーネントテスト
- [ ] **認証テスト**
  - ログイン・登録フォームテスト
  - 認証状態テスト

- [ ] **求人検索テスト**
  - 検索フィルターテスト
  - API統合テスト

- [ ] **E2Eテスト**
  - ユーザージャーニーテスト
  - Playwright設定済み（要実装）

---

## 📦 状態管理・データ管理

### 12. 状態管理
- [ ] **Context API実装**
  - AuthContext
  - ThemeContext
  - ToastContext

- [ ] **クライアントサイド状態管理**
  - 検索フィルター状態
  - UI状態管理

---

## 🔍 実装推奨順序

### Phase 1: 基本機能 (1-2週間)
1. 認証システム (ログイン・登録)
2. 求人検索・一覧・詳細
3. 基本的なレイアウト

### Phase 2: ユーザー機能 (1週間)
1. プロフィール管理
2. 共通コンポーネント
3. カスタムフック

### Phase 3: 管理者・その他 (1週間)
1. 管理者画面
2. その他のページ
3. 高度な機能

### Phase 4: 品質向上 (1週間)
1. テスト実装
2. パフォーマンス最適化
3. アクセシビリティ対応

---

## 🛠️ 技術的考慮事項

### 既存リソース活用
- **API Client**: 完全実装済み - そのまま使用可能
- **Type Definitions**: 完全実装済み - 追加型定義が必要な場合のみ拡張
- **Test Setup**: 基本設定済み - テストケース実装のみ

### 依存関係
- Next.js 14 (App Router)
- TypeScript
- Tailwind CSS
- Heroicons
- Axios (API Client)
- Jest + Testing Library

### パフォーマンス最適化
- Server Components活用
- 画像最適化
- バンドルサイズ最適化
- キャッシュ戦略

---

## 📈 見積もり工数

| カテゴリ | 工数 | 説明 |
|---------|------|------|
| **基本機能** | 40-60時間 | 認証・求人検索・詳細・プロフィール |
| **レイアウト・共通** | 30-40時間 | ヘッダー・フッター・共通コンポーネント |
| **管理者機能** | 20-30時間 | 管理者画面・ダッシュボード |
| **テスト実装** | 20-30時間 | コンポーネント・E2Eテスト |
| **その他・最適化** | 15-25時間 | その他ページ・パフォーマンス |
| **合計** | **125-185時間** | **約3-5週間** |

---

## ⚠️ 注意事項

1. **API連携**: バックエンドAPIが既に実装済みのため、API仕様に合わせて実装
2. **認証**: JWT認証が実装済み - フロントエンド側で適切に処理
3. **レスポンシブ**: モバイルファーストで実装
4. **SEO**: Next.js App Routerの機能を活用してSEO最適化
5. **アクセシビリティ**: WCAG 2.1 AA準拠

この実装により、バックエンドと連携した完全に機能するJob Matching Systemが完成します。