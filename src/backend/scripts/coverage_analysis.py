#!/usr/bin/env python3
"""
テストカバレッジ分析スクリプト
T019: テストカバレッジメトリクスの設定

カバレッジレポートの分析と品質メトリクス生成
"""

import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, List, Any, Optional
import argparse
import subprocess
import sys


class CoverageAnalyzer:
    """テストカバレッジ分析クラス"""

    def __init__(self, coverage_file: str = "coverage.json"):
        self.coverage_file = coverage_file
        self.coverage_data = None
        self.load_coverage_data()

    def load_coverage_data(self):
        """カバレッジデータの読み込み"""
        if os.path.exists(self.coverage_file):
            with open(self.coverage_file, 'r', encoding='utf-8') as f:
                self.coverage_data = json.load(f)
            print(f"📊 Coverage data loaded from {self.coverage_file}")
        else:
            print(f"⚠️ Coverage file not found: {self.coverage_file}")

    def get_overall_coverage(self) -> Dict[str, float]:
        """全体のカバレッジ取得"""
        if not self.coverage_data:
            return {}

        totals = self.coverage_data.get('totals', {})
        return {
            'line_coverage': totals.get('percent_covered', 0),
            'branch_coverage': totals.get('percent_covered_branches', 0) if 'percent_covered_branches' in totals else 0,
            'lines_covered': totals.get('covered_lines', 0),
            'lines_total': totals.get('num_statements', 0),
            'branches_covered': totals.get('covered_branches', 0) if 'covered_branches' in totals else 0,
            'branches_total': totals.get('num_branches', 0) if 'num_branches' in totals else 0,
            'missing_lines': totals.get('missing_lines', 0)
        }

    def get_file_coverage(self) -> List[Dict[str, Any]]:
        """ファイル別カバレッジ取得"""
        if not self.coverage_data:
            return []

        files_data = []
        files = self.coverage_data.get('files', {})

        for file_path, file_data in files.items():
            summary = file_data.get('summary', {})

            file_info = {
                'file_path': file_path,
                'line_coverage': summary.get('percent_covered', 0),
                'lines_covered': summary.get('covered_lines', 0),
                'lines_total': summary.get('num_statements', 0),
                'missing_lines': summary.get('missing_lines', 0),
                'excluded_lines': summary.get('excluded_lines', 0)
            }

            # ブランチカバレッジ（利用可能な場合）
            if 'percent_covered_branches' in summary:
                file_info['branch_coverage'] = summary['percent_covered_branches']
                file_info['branches_covered'] = summary.get('covered_branches', 0)
                file_info['branches_total'] = summary.get('num_branches', 0)

            files_data.append(file_info)

        # カバレッジ率でソート（低い順）
        return sorted(files_data, key=lambda x: x['line_coverage'])

    def identify_coverage_gaps(self, threshold: float = 80.0) -> List[Dict[str, Any]]:
        """カバレッジが不足しているファイルを特定"""
        file_coverage = self.get_file_coverage()

        gaps = []
        for file_info in file_coverage:
            if file_info['line_coverage'] < threshold:
                gap_info = {
                    'file_path': file_info['file_path'],
                    'current_coverage': file_info['line_coverage'],
                    'target_coverage': threshold,
                    'gap': threshold - file_info['line_coverage'],
                    'missing_lines_count': file_info['missing_lines'],
                    'priority': self._calculate_priority(file_info)
                }
                gaps.append(gap_info)

        return sorted(gaps, key=lambda x: x['priority'], reverse=True)

    def _calculate_priority(self, file_info: Dict[str, Any]) -> float:
        """ファイルの優先度計算"""
        # ファイルパスに基づく重要度
        file_path = file_info['file_path']

        priority_weights = {
            'app/core/': 1.0,      # コアモジュール
            'app/models/': 0.9,    # データモデル
            'app/services/': 0.8,  # ビジネスロジック
            'app/api/': 0.7,       # API エンドポイント
            'app/utils/': 0.6,     # ユーティリティ
            'app/schemas/': 0.5,   # スキーマ定義
        }

        weight = 0.4  # デフォルト重要度
        for path_prefix, w in priority_weights.items():
            if file_path.startswith(path_prefix):
                weight = w
                break

        # カバレッジギャップの大きさも考慮
        gap_factor = file_info['line_coverage'] / 100.0
        lines_factor = min(file_info['lines_total'] / 100.0, 1.0)

        return weight * (1 - gap_factor) * lines_factor

    def generate_coverage_report(self) -> Dict[str, Any]:
        """包括的なカバレッジレポート生成"""
        overall = self.get_overall_coverage()
        file_coverage = self.get_file_coverage()
        gaps = self.identify_coverage_gaps()

        # 統計計算
        if file_coverage:
            coverage_scores = [f['line_coverage'] for f in file_coverage]
            avg_coverage = sum(coverage_scores) / len(coverage_scores)
            low_coverage_files = len([f for f in file_coverage if f['line_coverage'] < 70])
            high_coverage_files = len([f for f in file_coverage if f['line_coverage'] >= 90])
        else:
            avg_coverage = 0
            low_coverage_files = 0
            high_coverage_files = 0

        report = {
            'timestamp': datetime.now().isoformat(),
            'overall_coverage': overall,
            'summary_stats': {
                'total_files': len(file_coverage),
                'average_coverage': avg_coverage,
                'files_below_70_percent': low_coverage_files,
                'files_above_90_percent': high_coverage_files,
                'coverage_distribution': self._calculate_coverage_distribution(file_coverage)
            },
            'coverage_gaps': gaps[:10],  # 上位10件
            'recommendations': self._generate_coverage_recommendations(overall, gaps),
            'quality_gates': {
                'line_coverage_target': 80.0,
                'branch_coverage_target': 70.0,
                'file_coverage_target': 75.0,
                'status': self._evaluate_quality_gates(overall, avg_coverage)
            },
            'detailed_files': file_coverage
        }

        return report

    def _calculate_coverage_distribution(self, file_coverage: List[Dict]) -> Dict[str, int]:
        """カバレッジ分布の計算"""
        distribution = {
            '0-20%': 0,
            '21-40%': 0,
            '41-60%': 0,
            '61-80%': 0,
            '81-100%': 0
        }

        for file_info in file_coverage:
            coverage = file_info['line_coverage']
            if coverage <= 20:
                distribution['0-20%'] += 1
            elif coverage <= 40:
                distribution['21-40%'] += 1
            elif coverage <= 60:
                distribution['41-60%'] += 1
            elif coverage <= 80:
                distribution['61-80%'] += 1
            else:
                distribution['81-100%'] += 1

        return distribution

    def _generate_coverage_recommendations(self, overall: Dict, gaps: List[Dict]) -> List[str]:
        """カバレッジ改善の提案生成"""
        recommendations = []

        # 全体カバレッジに基づく提案
        line_coverage = overall.get('line_coverage', 0)

        if line_coverage < 70:
            recommendations.append("全体のラインカバレッジが70%を下回っています。重要なビジネスロジックから優先的にテストを追加してください。")
        elif line_coverage < 80:
            recommendations.append("カバレッジ80%達成まであと少しです。カバレッジが低いファイルを重点的にテストしてください。")

        # ブランチカバレッジ
        branch_coverage = overall.get('branch_coverage', 0)
        if branch_coverage > 0 and branch_coverage < 70:
            recommendations.append("ブランチカバレッジが低いです。条件分岐のテストケースを増やしてください。")

        # 個別ファイルに基づく提案
        if gaps:
            high_priority_gaps = [g for g in gaps[:5] if g['priority'] > 0.7]
            if high_priority_gaps:
                recommendations.append(f"優先度の高いファイル（{len(high_priority_gaps)}件）のカバレッジ改善を推奨します。")

        # 具体的な対策
        if line_coverage < 90:
            recommendations.extend([
                "単体テストの追加: 各関数・メソッドに対する基本的なテストケース",
                "エッジケーステスト: 境界値や異常系のテストケース",
                "統合テスト: コンポーネント間の連携テスト"
            ])

        return recommendations

    def _evaluate_quality_gates(self, overall: Dict, avg_coverage: float) -> str:
        """品質ゲートの評価"""
        line_coverage = overall.get('line_coverage', 0)
        branch_coverage = overall.get('branch_coverage', 0)

        if line_coverage >= 80 and branch_coverage >= 70 and avg_coverage >= 75:
            return "PASSED"
        elif line_coverage >= 70 and avg_coverage >= 65:
            return "WARNING"
        else:
            return "FAILED"

    def export_to_junit(self, output_file: str = "coverage_junit.xml"):
        """JUnit形式でカバレッジ結果をエクスポート"""
        overall = self.get_overall_coverage()

        # JUnit XML生成
        root = ET.Element("testsuite")
        root.set("name", "Coverage Analysis")
        root.set("tests", "4")
        root.set("failures", "0")
        root.set("errors", "0")

        # ライン カバレッジテスト
        testcase = ET.SubElement(root, "testcase")
        testcase.set("classname", "coverage")
        testcase.set("name", "line_coverage")
        testcase.set("time", "0.001")

        line_coverage = overall.get('line_coverage', 0)
        if line_coverage < 80:
            failure = ET.SubElement(testcase, "failure")
            failure.set("message", f"Line coverage {line_coverage}% below threshold 80%")

        # ブランチカバレッジテスト
        testcase = ET.SubElement(root, "testcase")
        testcase.set("classname", "coverage")
        testcase.set("name", "branch_coverage")
        testcase.set("time", "0.001")

        branch_coverage = overall.get('branch_coverage', 0)
        if branch_coverage < 70:
            failure = ET.SubElement(testcase, "failure")
            failure.set("message", f"Branch coverage {branch_coverage}% below threshold 70%")

        # XMLファイル保存
        tree = ET.ElementTree(root)
        tree.write(output_file, encoding='utf-8', xml_declaration=True)
        print(f"📄 JUnit coverage report exported to {output_file}")

    def create_coverage_badge_data(self) -> Dict[str, Any]:
        """カバレッジバッジ用データ生成"""
        overall = self.get_overall_coverage()
        line_coverage = overall.get('line_coverage', 0)

        # バッジの色決定
        if line_coverage >= 90:
            color = "brightgreen"
        elif line_coverage >= 80:
            color = "green"
        elif line_coverage >= 70:
            color = "yellow"
        elif line_coverage >= 60:
            color = "orange"
        else:
            color = "red"

        return {
            "schemaVersion": 1,
            "label": "coverage",
            "message": f"{line_coverage:.1f}%",
            "color": color
        }


def run_coverage_analysis():
    """カバレッジ分析の実行"""
    print("🧪 Running test coverage analysis...")

    # pytest実行
    try:
        result = subprocess.run([
            "python", "-m", "pytest",
            "--cov=app",
            "--cov-report=json:coverage.json",
            "--cov-report=xml:coverage.xml",
            "--cov-report=html:htmlcov",
            "--cov-branch",
            "--tb=no",
            "-q"
        ], capture_output=True, text=True, cwd=".")

        if result.returncode != 0:
            print(f"⚠️ Some tests failed, but continuing with coverage analysis")
            print(f"STDERR: {result.stderr}")

    except Exception as e:
        print(f"❌ Error running pytest: {e}")
        return False

    return True


def main():
    parser = argparse.ArgumentParser(description="Test Coverage Analysis")
    parser.add_argument("--coverage-file", default="coverage.json",
                       help="Coverage JSON file path")
    parser.add_argument("--run-tests", action="store_true",
                       help="Run tests before analysis")
    parser.add_argument("--output", default="coverage_analysis_report.json",
                       help="Output report file")
    parser.add_argument("--junit", action="store_true",
                       help="Export JUnit format")
    parser.add_argument("--badge", action="store_true",
                       help="Generate coverage badge data")

    args = parser.parse_args()

    # テスト実行
    if args.run_tests:
        if not run_coverage_analysis():
            print("❌ Coverage analysis failed")
            sys.exit(1)

    # 分析実行
    analyzer = CoverageAnalyzer(args.coverage_file)

    if not analyzer.coverage_data:
        print("❌ No coverage data available")
        sys.exit(1)

    # レポート生成
    report = analyzer.generate_coverage_report()

    # レポート保存
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # 結果表示
    overall = report['overall_coverage']
    print(f"\n📊 Coverage Analysis Results:")
    print(f"  Line Coverage: {overall.get('line_coverage', 0):.1f}%")
    print(f"  Branch Coverage: {overall.get('branch_coverage', 0):.1f}%")
    print(f"  Files Analyzed: {report['summary_stats']['total_files']}")
    print(f"  Quality Gate: {report['quality_gates']['status']}")

    if report['coverage_gaps']:
        print(f"\n🔍 Top Coverage Gaps:")
        for gap in report['coverage_gaps'][:3]:
            print(f"  - {gap['file_path']}: {gap['current_coverage']:.1f}% (gap: {gap['gap']:.1f}%)")

    # 追加エクスポート
    if args.junit:
        analyzer.export_to_junit()

    if args.badge:
        badge_data = analyzer.create_coverage_badge_data()
        with open("coverage_badge.json", "w") as f:
            json.dump(badge_data, f, indent=2)
        print("🏷️ Coverage badge data generated: coverage_badge.json")

    print(f"\n📄 Detailed report saved: {args.output}")

    # 品質ゲートチェック
    if report['quality_gates']['status'] == "FAILED":
        print("❌ Coverage quality gates failed")
        sys.exit(1)
    elif report['quality_gates']['status'] == "WARNING":
        print("⚠️ Coverage quality gates warning")
        sys.exit(0)
    else:
        print("✅ Coverage quality gates passed")


if __name__ == "__main__":
    main()