#!/usr/bin/env python3
"""
Lighthouse CI パフォーマンス分析スクリプト
T018: パフォーマンステスト用Lighthouse CIの実装

Lighthouse CI結果の詳細分析とレポート生成
"""

import json
import os
import glob
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional
import statistics


class LighthouseAnalyzer:
    """Lighthouse CI結果分析クラス"""

    def __init__(self, results_dir: str = ".lighthouseci"):
        self.results_dir = results_dir
        self.results = []
        self.load_results()

    def load_results(self):
        """Lighthouse結果ファイルを読み込み"""
        pattern = os.path.join(self.results_dir, "lhr-*.json")
        result_files = glob.glob(pattern)

        for file_path in result_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    result = json.load(f)
                    self.results.append(result)
            except Exception as e:
                print(f"⚠️ Failed to load {file_path}: {e}")

        print(f"📊 Loaded {len(self.results)} Lighthouse results")

    def analyze_performance_metrics(self) -> Dict[str, Any]:
        """パフォーマンスメトリクスの分析"""
        metrics_data = {
            'first_contentful_paint': [],
            'largest_contentful_paint': [],
            'cumulative_layout_shift': [],
            'total_blocking_time': [],
            'speed_index': [],
            'interactive': []
        }

        for result in self.results:
            audits = result.get('audits', {})

            # Core Web Vitals収集
            if 'first-contentful-paint' in audits:
                fcp = audits['first-contentful-paint'].get('numericValue', 0) / 1000
                metrics_data['first_contentful_paint'].append(fcp)

            if 'largest-contentful-paint' in audits:
                lcp = audits['largest-contentful-paint'].get('numericValue', 0) / 1000
                metrics_data['largest_contentful_paint'].append(lcp)

            if 'cumulative-layout-shift' in audits:
                cls = audits['cumulative-layout-shift'].get('numericValue', 0)
                metrics_data['cumulative_layout_shift'].append(cls)

            if 'total-blocking-time' in audits:
                tbt = audits['total-blocking-time'].get('numericValue', 0)
                metrics_data['total_blocking_time'].append(tbt)

            if 'speed-index' in audits:
                si = audits['speed-index'].get('numericValue', 0) / 1000
                metrics_data['speed_index'].append(si)

            if 'interactive' in audits:
                tti = audits['interactive'].get('numericValue', 0) / 1000
                metrics_data['interactive'].append(tti)

        # 統計値計算
        analysis = {}
        for metric, values in metrics_data.items():
            if values:
                analysis[metric] = {
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'min': min(values),
                    'max': max(values),
                    'count': len(values)
                }
                if len(values) > 1:
                    analysis[metric]['stdev'] = statistics.stdev(values)

        return analysis

    def analyze_opportunities(self) -> List[Dict[str, Any]]:
        """最適化機会の分析"""
        opportunities = []

        for result in self.results:
            url = result.get('finalUrl', 'Unknown')
            audits = result.get('audits', {})

            page_opportunities = {
                'url': url,
                'issues': []
            }

            # 主要な最適化項目をチェック
            optimization_audits = [
                'unused-css-rules',
                'unused-javascript',
                'render-blocking-resources',
                'unminified-css',
                'unminified-javascript',
                'uses-optimized-images',
                'modern-image-formats',
                'uses-text-compression',
                'offscreen-images',
                'efficient-animated-content'
            ]

            for audit_id in optimization_audits:
                if audit_id in audits:
                    audit = audits[audit_id]
                    score = audit.get('score', 1)
                    if score is not None and score < 1:  # スコアが1未満の場合は改善の余地あり
                        potential_savings = audit.get('details', {}).get('overallSavingsMs', 0)
                        page_opportunities['issues'].append({
                            'audit': audit_id,
                            'title': audit.get('title', audit_id),
                            'score': score,
                            'potential_savings_ms': potential_savings,
                            'description': audit.get('description', '')
                        })

            if page_opportunities['issues']:
                opportunities.append(page_opportunities)

        return opportunities

    def check_accessibility_issues(self) -> List[Dict[str, Any]]:
        """アクセシビリティ問題の分析"""
        accessibility_issues = []

        for result in self.results:
            url = result.get('finalUrl', 'Unknown')
            audits = result.get('audits', {})

            page_issues = {
                'url': url,
                'issues': []
            }

            # 主要なアクセシビリティ監査項目
            a11y_audits = [
                'color-contrast',
                'image-alt',
                'form-field-multiple-labels',
                'heading-order',
                'link-name',
                'button-name',
                'aria-allowed-attr',
                'aria-hidden-body',
                'aria-hidden-focus',
                'aria-valid-attr'
            ]

            for audit_id in a11y_audits:
                if audit_id in audits:
                    audit = audits[audit_id]
                    score = audit.get('score')
                    if score is not None and score < 1:
                        page_issues['issues'].append({
                            'audit': audit_id,
                            'title': audit.get('title', audit_id),
                            'score': score,
                            'description': audit.get('description', ''),
                            'impact': self._get_audit_impact(audit_id)
                        })

            if page_issues['issues']:
                accessibility_issues.append(page_issues)

        return accessibility_issues

    def _get_audit_impact(self, audit_id: str) -> str:
        """監査項目の影響度を取得"""
        high_impact = [
            'color-contrast', 'image-alt', 'form-field-multiple-labels',
            'link-name', 'button-name'
        ]
        medium_impact = [
            'heading-order', 'aria-allowed-attr', 'aria-valid-attr'
        ]

        if audit_id in high_impact:
            return 'high'
        elif audit_id in medium_impact:
            return 'medium'
        else:
            return 'low'

    def generate_comprehensive_report(self) -> Dict[str, Any]:
        """包括的なレポート生成"""
        if not self.results:
            return {"error": "No Lighthouse results found"}

        # 基本統計
        performance_analysis = self.analyze_performance_metrics()
        opportunities = self.analyze_opportunities()
        accessibility_issues = self.check_accessibility_issues()

        # カテゴリスコア集計
        category_scores = {
            'performance': [],
            'accessibility': [],
            'best-practices': [],
            'seo': []
        }

        page_results = []
        for result in self.results:
            url = result.get('finalUrl', 'Unknown')
            categories = result.get('categories', {})

            page_data = {'url': url}
            for category, scores_list in category_scores.items():
                score = categories.get(category, {}).get('score', 0) * 100
                scores_list.append(score)
                page_data[category] = score

            page_results.append(page_data)

        # 総合レポート
        report = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_pages': len(self.results),
                'category_averages': {
                    category: statistics.mean(scores) if scores else 0
                    for category, scores in category_scores.items()
                }
            },
            'performance_analysis': performance_analysis,
            'optimization_opportunities': opportunities,
            'accessibility_issues': accessibility_issues,
            'page_results': page_results,
            'recommendations': self._generate_recommendations(
                performance_analysis, opportunities, accessibility_issues
            )
        }

        return report

    def _generate_recommendations(self, performance_analysis: Dict,
                                 opportunities: List[Dict],
                                 accessibility_issues: List[Dict]) -> List[str]:
        """改善提案の生成"""
        recommendations = []

        # パフォーマンス関連の提案
        if 'largest_contentful_paint' in performance_analysis:
            lcp = performance_analysis['largest_contentful_paint']['mean']
            if lcp > 4.0:
                recommendations.append("LCP (Largest Contentful Paint) が4秒を超えています。画像最適化とサーバーレスポンス時間の改善を検討してください。")

        if 'cumulative_layout_shift' in performance_analysis:
            cls = performance_analysis['cumulative_layout_shift']['mean']
            if cls > 0.1:
                recommendations.append("CLS (Cumulative Layout Shift) が0.1を超えています。レイアウトシフトを引き起こす要素を特定し修正してください。")

        # 最適化機会に基づく提案
        common_issues = {}
        for page in opportunities:
            for issue in page['issues']:
                audit = issue['audit']
                common_issues[audit] = common_issues.get(audit, 0) + 1

        if common_issues:
            most_common = max(common_issues, key=common_issues.get)
            if most_common == 'unused-css-rules':
                recommendations.append("未使用のCSSルールが多数検出されました。CSSの最適化とツリーシェイキングを実装してください。")
            elif most_common == 'unused-javascript':
                recommendations.append("未使用のJavaScriptが検出されました。コード分割と遅延読み込みを検討してください。")
            elif most_common == 'uses-optimized-images':
                recommendations.append("画像最適化の機会があります。WebPフォーマットや適切なサイズ調整を実装してください。")

        # アクセシビリティ関連の提案
        if accessibility_issues:
            high_impact_issues = sum(
                1 for page in accessibility_issues
                for issue in page['issues']
                if issue['impact'] == 'high'
            )
            if high_impact_issues > 0:
                recommendations.append(f"高影響度のアクセシビリティ問題が{high_impact_issues}件検出されました。カラーコントラストやalt属性の設定を優先的に修正してください。")

        return recommendations

    def save_report(self, output_file: str = "lighthouse_analysis_report.json"):
        """レポートをファイルに保存"""
        report = self.generate_comprehensive_report()

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        print(f"📊 Analysis report saved to {output_file}")
        return report


def create_performance_dashboard():
    """パフォーマンスダッシュボード用のHTMLレポート生成"""
    dashboard_html = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lighthouse CI Performance Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .metric { background: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }
        .score { font-size: 24px; font-weight: bold; }
        .good { color: #0f9d58; }
        .average { color: #ff9800; }
        .poor { color: #f44336; }
        .recommendations { background: #e3f2fd; padding: 15px; border-radius: 5px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <h1>📊 Lighthouse CI Performance Dashboard</h1>

    <div id="summary"></div>
    <div id="metrics-charts"></div>
    <div id="recommendations"></div>
    <div id="detailed-results"></div>

    <script>
        // レポートデータを読み込んでダッシュボードを生成
        // 実際の実装では、lighthouse_analysis_report.jsonからデータを読み込み
        console.log('Lighthouse CI Dashboard initialized');
    </script>
</body>
</html>
"""

    with open("lighthouse_dashboard.html", "w", encoding="utf-8") as f:
        f.write(dashboard_html)

    print("📈 Performance dashboard created: lighthouse_dashboard.html")


def main():
    parser = argparse.ArgumentParser(description="Lighthouse CI Performance Analysis")
    parser.add_argument("--results-dir", default=".lighthouseci",
                       help="Directory containing Lighthouse results")
    parser.add_argument("--output", default="lighthouse_analysis_report.json",
                       help="Output report file")
    parser.add_argument("--dashboard", action="store_true",
                       help="Generate HTML dashboard")

    args = parser.parse_args()

    # 分析実行
    analyzer = LighthouseAnalyzer(args.results_dir)
    report = analyzer.save_report(args.output)

    # サマリー表示
    if report and 'summary' in report:
        print("\n📊 Performance Summary:")
        for category, score in report['summary']['category_averages'].items():
            print(f"  {category.title()}: {score:.1f}/100")

        if report.get('recommendations'):
            print("\n💡 Key Recommendations:")
            for i, rec in enumerate(report['recommendations'][:3], 1):
                print(f"  {i}. {rec}")

    # ダッシュボード生成
    if args.dashboard:
        create_performance_dashboard()

    print("\n✅ Lighthouse CI analysis completed!")


if __name__ == "__main__":
    main()