# Next.js 14 管理画面インターフェース

求人マッチングシステムの管理画面 - 日次40万件マッチング処理システムの監視・制御インターフェース

## 🎯 システム概要

### 主要機能

1. **ダッシュボード** - システム全体の監視
2. **求人管理** - 求人データのCRUD操作
3. **ユーザー管理** - ユーザー情報・プロファイル管理
4. **バッチ処理制御** - 日次処理の監視・制御
5. **分析レポート** - マッチング効果・システム分析
6. **システム管理** - 設定・ログ・メンテナンス

### 技術スタック

- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript 5.2
- **Styling**: Tailwind CSS 3.3
- **State Management**: React Query
- **Forms**: React Hook Form + Zod
- **Charts**: Recharts
- **UI Components**: Headless UI + Heroicons
- **Testing**: Jest + Testing Library + Playwright

## 🏗️ ディレクトリ構造

```
src/frontend/src/
├── app/                    # Next.js App Router
│   ├── page.tsx           # ダッシュボード
│   ├── layout.tsx         # レイアウト
│   ├── jobs/              # 求人管理
│   ├── users/             # ユーザー管理
│   ├── batches/           # バッチ処理
│   ├── analytics/         # 分析レポート
│   └── system/            # システム管理
├── components/            # 共通コンポーネント
│   ├── ui/               # 基本UIコンポーネント
│   ├── forms/            # フォームコンポーネント
│   ├── charts/           # チャートコンポーネント
│   └── layout/           # レイアウトコンポーネント
├── hooks/                # カスタムフック
├── lib/                  # ユーティリティ
├── types/                # TypeScript型定義
└── utils/                # ヘルパー関数
```

## 📊 主要画面構成

### 1. ダッシュボード (`/`)

```typescript
export default function Dashboard() {
  const dashboardStats = [
    {
      title: '今日の処理求人数',
      value: '75,432',
      change: '+12.5%',
      icon: ChartBarIcon
    },
    {
      title: 'アクティブユーザー',
      value: '8,924',
      change: '+5.2%',
      icon: UserGroupIcon
    },
    {
      title: '配信完了メール',
      value: '9,156',
      change: '+8.1%',
      icon: EnvelopeIcon
    },
    {
      title: 'マッチング精度',
      value: '94.2%',
      change: '+2.3%',
      icon: CpuChipIcon
    }
  ]

  return (
    <div className="space-y-6">
      {/* 統計カード */}
      <StatsGrid stats={dashboardStats} />

      {/* システムステータス */}
      <SystemStatus />

      {/* バッチ処理状況 */}
      <BatchMonitor />

      {/* パフォーマンスチャート */}
      <PerformanceCharts />
    </div>
  )
}
```

### 2. 求人管理 (`/jobs`)

**機能**:
- 求人一覧・検索・フィルタリング
- 求人詳細表示・編集
- スコア計算・表示
- バルクスコア計算
- 統計ダッシュボード

**主要コンポーネント**:
```typescript
// 求人一覧テーブル
<JobsTable
  data={jobs}
  onEdit={handleEdit}
  onDelete={handleDelete}
  onCalculateScore={handleCalculateScore}
/>

// 求人検索フォーム
<JobSearchForm
  onSearch={handleSearch}
  filters={searchFilters}
/>

// スコア表示コンポーネント
<JobScoreDisplay
  basicScore={job.basicScore}
  seoScore={job.seoScore}
  personalizedScore={job.personalizedScore}
/>
```

### 3. ユーザー管理 (`/users`)

**機能**:
- ユーザー一覧・プロファイル表示
- 行動履歴分析
- セグメント分析
- アクティビティ監視

**主要コンポーネント**:
```typescript
// ユーザー一覧
<UsersTable
  data={users}
  columns={userColumns}
  onViewProfile={handleViewProfile}
/>

// ユーザープロファイル
<UserProfile
  user={selectedUser}
  profile={userProfile}
  actions={userActions}
/>

// 行動分析チャート
<UserBehaviorChart
  data={behaviorData}
  timeRange={timeRange}
/>
```

### 4. バッチ処理制御 (`/batches`)

**機能**:
- バッチ実行・停止・スケジュール管理
- 処理進捗・ステータス監視
- 実行履歴・ログ表示
- パフォーマンスメトリクス

**主要コンポーネント**:
```typescript
// バッチ実行制御
<BatchControl
  onExecute={handleExecute}
  onStop={handleStop}
  currentStatus={batchStatus}
/>

// 進捗表示
<BatchProgress
  phases={batchPhases}
  currentPhase={currentPhase}
  progress={progressPercentage}
/>

// 実行履歴
<BatchHistory
  history={batchHistory}
  onViewDetails={handleViewDetails}
/>
```

### 5. 分析レポート (`/analytics`)

**機能**:
- マッチング効果分析
- メール配信効果分析
- スコア分布分析
- ユーザー行動パターン分析

**主要コンポーネント**:
```typescript
// マッチング分析
<MatchingAnalytics
  timeframe={timeframe}
  data={matchingData}
/>

// メール効果分析
<EmailAnalytics
  metrics={emailMetrics}
  sectionPerformance={sectionData}
/>

// スコア分布
<ScoreDistribution
  basicScores={basicScoreData}
  seoScores={seoScoreData}
  personalizedScores={personalizedScoreData}
/>
```

### 6. システム管理 (`/system`)

**機能**:
- システム設定・環境情報
- ログ表示・検索
- メンテナンス機能
- ヘルスチェック

**主要コンポーネント**:
```typescript
// システム設定
<SystemConfig
  config={systemConfig}
  onUpdate={handleConfigUpdate}
/>

// ログビューア
<LogViewer
  logs={systemLogs}
  filters={logFilters}
  onFilter={handleFilter}
/>

// メンテナンス制御
<MaintenanceControl
  onExecute={handleMaintenance}
  maintenanceTypes={maintenanceOptions}
/>
```

## 🎨 UIコンポーネント設計

### 基本コンポーネント

```typescript
// ダッシュボードカード
interface DashboardCardProps {
  title: string
  value: string | number
  change?: string
  changeType?: 'positive' | 'negative' | 'neutral'
  icon?: React.ComponentType<{ className?: string }>
  description?: string
}

// データテーブル
interface DataTableProps<T> {
  data: T[]
  columns: ColumnDef<T>[]
  onRowClick?: (row: T) => void
  onSort?: (column: string, direction: 'asc' | 'desc') => void
  pagination?: boolean
  loading?: boolean
}

// チャートラッパー
interface ChartContainerProps {
  title: string
  data: any[]
  type: 'line' | 'bar' | 'pie' | 'area'
  height?: number
  responsive?: boolean
}
```

### フォームコンポーネント

```typescript
// 検索フォーム
interface SearchFormProps {
  fields: SearchField[]
  onSearch: (values: SearchValues) => void
  onReset: () => void
  initialValues?: Partial<SearchValues>
}

// バルク操作フォーム
interface BulkActionFormProps {
  selectedItems: string[]
  actions: BulkAction[]
  onExecute: (action: string, items: string[]) => void
  onCancel: () => void
}
```

## 🔄 状態管理とAPI統合

### React Query設定

```typescript
// API クライント設定
const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  headers: {
    'Authorization': `Bearer ${getAuthToken()}`,
    'Content-Type': 'application/json'
  }
})

// カスタムフック例
export function useJobs(params: JobSearchParams) {
  return useQuery({
    queryKey: ['jobs', params],
    queryFn: () => api.get('/api/v1/jobs', { params }),
    staleTime: 5 * 60 * 1000, // 5分
    retry: 3
  })
}

export function useBatchStatus(batchId?: string) {
  return useQuery({
    queryKey: ['batch-status', batchId],
    queryFn: () => api.get(`/api/v1/batches/status/${batchId}`),
    enabled: !!batchId,
    refetchInterval: 5000 // 5秒ごと
  })
}
```

### 型定義

```typescript
// API レスポンス型
interface JobResponse {
  job_id: number
  application_name: string
  company_name: string
  employment_type_cd: number
  salary: string
  pref_cd: number
  city_cd: number
  fee: number
  reg_date: string
  basic_score?: number
  seo_score?: number
}

interface BatchStatusResponse {
  batch_id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  current_phase: string
  progress_percentage: number
  started_at: string
  estimated_completion?: string
}
```

## 📱 レスポンシブデザイン

### Tailwind CSS設定

```typescript
// レスポンシブブレークポイント
const screens = {
  sm: '640px',   // タブレット
  md: '768px',   // 小型デスクトップ
  lg: '1024px',  // デスクトップ
  xl: '1280px',  // 大型デスクトップ
  '2xl': '1536px'
}

// グリッドレイアウト例
<div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
  {/* カード */}
</div>

// テーブルレスポンシブ
<div className="overflow-x-auto">
  <table className="min-w-full divide-y divide-gray-200">
    {/* テーブル内容 */}
  </table>
</div>
```

## ⚡ パフォーマンス最適化

### 1. コード分割

```typescript
// 動的インポート
const JobsPage = dynamic(() => import('./jobs/page'), {
  loading: () => <LoadingSkeleton />
})

const AnalyticsPage = dynamic(() => import('./analytics/page'), {
  ssr: false // クライアントサイドのみ
})
```

### 2. メモ化

```typescript
// useMemo for expensive calculations
const processedData = useMemo(() => {
  return jobs.map(job => ({
    ...job,
    totalScore: calculateTotalScore(job)
  }))
}, [jobs])

// useCallback for event handlers
const handleSearch = useCallback((params: SearchParams) => {
  setSearchParams(params)
}, [])
```

### 3. 仮想化

```typescript
// 大量データ表示時の仮想化
import { FixedSizeList as List } from 'react-window'

<List
  height={600}
  itemCount={jobs.length}
  itemSize={80}
  itemData={jobs}
>
  {JobRowRenderer}
</List>
```

## 🧪 テスト戦略

### 単体テスト

```typescript
// コンポーネントテスト
describe('DashboardCard', () => {
  it('should display correct stats', () => {
    render(
      <DashboardCard
        title="Test Metric"
        value="1,234"
        change="+5.2%"
        changeType="positive"
      />
    )

    expect(screen.getByText('Test Metric')).toBeInTheDocument()
    expect(screen.getByText('1,234')).toBeInTheDocument()
    expect(screen.getByText('+5.2%')).toBeInTheDocument()
  })
})

// カスタムフックテスト
describe('useJobs', () => {
  it('should fetch jobs data', async () => {
    const { result } = renderHook(() => useJobs({}))

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(result.current.data).toBeDefined()
  })
})
```

### E2Eテスト

```typescript
// Playwright テスト
import { test, expect } from '@playwright/test'

test('dashboard displays system stats', async ({ page }) => {
  await page.goto('/')

  await expect(page.locator('[data-testid="dashboard-stats"]')).toBeVisible()
  await expect(page.locator('[data-testid="batch-status"]')).toBeVisible()
  await expect(page.locator('[data-testid="system-health"]')).toBeVisible()
})

test('can execute batch process', async ({ page }) => {
  await page.goto('/batches')

  await page.click('[data-testid="execute-batch-btn"]')
  await page.selectOption('[data-testid="batch-type"]', 'daily_full')
  await page.click('[data-testid="confirm-execute"]')

  await expect(page.locator('[data-testid="batch-started-message"]')).toBeVisible()
})
```

## 🚀 デプロイとモニタリング

### ビルド設定

```javascript
// next.config.js
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  experimental: {
    serverComponentsExternalPackages: ['axios']
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.API_URL,
  },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${process.env.API_URL}/api/:path*`
      }
    ]
  }
}

module.exports = nextConfig
```

### Docker設定

```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

FROM node:18-alpine AS runner
WORKDIR /app

COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/static ./.next/static

EXPOSE 3000
CMD ["node", "server.js"]
```

### パフォーマンス監視

```typescript
// Web Vitals 監視
import { getCLS, getFID, getFCP, getLCP, getTTFB } from 'web-vitals'

function sendToAnalytics(metric) {
  // Google Analytics or custom analytics
  gtag('event', metric.name, {
    value: Math.round(metric.value),
    custom_parameter: metric.value,
  })
}

getCLS(sendToAnalytics)
getFID(sendToAnalytics)
getFCP(sendToAnalytics)
getLCP(sendToAnalytics)
getTTFB(sendToAnalytics)
```

## 📋 開発・運用

### 開発コマンド

```bash
# 開発サーバー起動
npm run dev

# 型チェック
npm run type-check

# リント・フォーマット
npm run lint
npm run format

# テスト実行
npm run test
npm run test:e2e

# ビルド
npm run build
npm run start
```

### 環境変数

```env
# .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_ENV=development
NEXTAUTH_SECRET=your-secret-key
NEXTAUTH_URL=http://localhost:3000
```

この Next.js 14 管理画面により、求人マッチングシステムの包括的な監視・制御が可能になります。リアルタイム監視、直感的なUI、高いパフォーマンスを実現する現代的なWebアプリケーションです。