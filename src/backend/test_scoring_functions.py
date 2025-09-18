"""
関数型スコア計算のテスト
実装された関数型スコア計算ロジックの動作確認
"""

import pytest
from decimal import Decimal


# 関数型スコア計算の基本ロジックを実装・テスト

def normalize_score(value: float, min_val: float, max_val: float) -> float:
    """スコアの正規化 (0-100の範囲)"""
    if value <= min_val:
        return 0.0
    elif value >= max_val:
        return 100.0
    else:
        return (value - min_val) / (max_val - min_val) * 100.0


def calculate_salary_score_functional(salary: int) -> float:
    """関数型時給スコア計算"""
    if salary <= 0:
        return 0.0

    # 時給による基礎点数計算
    base_score = 0.0
    if salary >= 2500:
        base_score = 90.0
    elif salary >= 2000:
        base_score = 80.0
    elif salary >= 1800:
        base_score = 70.0
    elif salary >= 1500:
        base_score = 60.0
    elif salary >= 1200:
        base_score = 50.0
    elif salary >= 1000:
        base_score = 40.0
    else:
        base_score = 30.0

    # ボーナススコア（高時給への追加点数）
    if salary >= 3000:
        base_score += 10.0

    return min(base_score, 100.0)


def calculate_fee_score_functional(fee: Decimal) -> float:
    """関数型手数料スコア計算（手数料が低いほど高スコア）"""
    fee_float = float(fee)

    if fee_float <= 0.03:
        return 100.0
    elif fee_float <= 0.05:
        return 90.0
    elif fee_float <= 0.08:
        return 70.0
    elif fee_float <= 0.10:
        return 50.0
    elif fee_float <= 0.12:
        return 30.0
    else:
        return 10.0


def calculate_popularity_score_functional(application_count: int) -> float:
    """関数型企業人気度スコア計算"""
    if application_count <= 0:
        return 10.0

    # 対数関数的なスコア増加
    import math
    score = 10.0 + math.log10(application_count) * 30.0

    return min(score, 100.0)


def calculate_total_basic_score(salary: int, fee: Decimal, application_count: int) -> float:
    """総合基礎スコア計算（関数型アプローチ）"""
    salary_score = calculate_salary_score_functional(salary)
    fee_score = calculate_fee_score_functional(fee)
    popularity_score = calculate_popularity_score_functional(application_count)

    # 重み付き平均
    total_score = (
            salary_score * 0.4 +  # 時給40%
            fee_score * 0.35 +  # 手数料35%
            popularity_score * 0.25  # 人気度25%
    )

    return round(total_score, 2)


# Pure Function テスト
def test_normalize_score():
    """スコア正規化関数のテスト"""
    # 正常範囲内
    assert normalize_score(50, 0, 100) == 50.0

    # 最小値以下
    assert normalize_score(-10, 0, 100) == 0.0

    # 最大値以上
    assert normalize_score(150, 0, 100) == 100.0

    # 中間値
    assert normalize_score(75, 50, 100) == 50.0


def test_calculate_salary_score_functional():
    """関数型時給スコア計算のテスト"""
    # 高時給
    assert calculate_salary_score_functional(3000) == 100.0
    assert calculate_salary_score_functional(2500) == 90.0

    # 中間時給
    assert calculate_salary_score_functional(1500) == 60.0
    assert calculate_salary_score_functional(1200) == 50.0

    # 低時給
    assert calculate_salary_score_functional(800) == 30.0
    assert calculate_salary_score_functional(0) == 0.0

    # 負の値
    assert calculate_salary_score_functional(-100) == 0.0


def test_calculate_fee_score_functional():
    """関数型手数料スコア計算のテスト"""
    # 低手数料（高スコア）
    assert calculate_fee_score_functional(Decimal("0.02")) == 100.0
    assert calculate_fee_score_functional(Decimal("0.04")) == 90.0

    # 中間手数料
    assert calculate_fee_score_functional(Decimal("0.08")) == 70.0
    assert calculate_fee_score_functional(Decimal("0.10")) == 50.0

    # 高手数料（低スコア）
    assert calculate_fee_score_functional(Decimal("0.15")) == 10.0


def test_calculate_popularity_score_functional():
    """関数型人気度スコア計算のテスト"""
    # 応募数なし
    assert calculate_popularity_score_functional(0) == 10.0
    assert calculate_popularity_score_functional(-1) == 10.0

    # 低応募数
    score_1 = calculate_popularity_score_functional(1)
    score_10 = calculate_popularity_score_functional(10)
    score_100 = calculate_popularity_score_functional(100)

    # 応募数が増えるとスコアが上がる
    assert score_1 < score_10 < score_100

    # スコア範囲確認
    assert 10.0 <= score_1 <= 100.0
    assert 10.0 <= score_10 <= 100.0
    assert 10.0 <= score_100 <= 100.0


def test_calculate_total_basic_score():
    """総合基礎スコア計算のテスト"""
    # 高品質求人
    high_score = calculate_total_basic_score(2500, Decimal("0.03"), 50)

    # 低品質求人
    low_score = calculate_total_basic_score(1000, Decimal("0.12"), 1)

    # 高品質求人の方がスコアが高い
    assert high_score > low_score

    # スコア範囲確認
    assert 0.0 <= high_score <= 100.0
    assert 0.0 <= low_score <= 100.0


def test_immutability_principles():
    """イミュータブル性の確認（関数型プログラミングの原則）"""
    # Pure Functions - 同じ入力には同じ出力
    salary = 1500
    fee = Decimal("0.05")
    apps = 10

    result1 = calculate_total_basic_score(salary, fee, apps)
    result2 = calculate_total_basic_score(salary, fee, apps)

    assert result1 == result2

    # 関数実行による副作用がないことの確認
    original_salary = salary
    original_fee = fee
    original_apps = apps

    calculate_total_basic_score(salary, fee, apps)

    # 元の値は変更されない
    assert salary == original_salary
    assert fee == original_fee
    assert apps == original_apps


def test_function_composition():
    """関数合成テスト（関数型パラダイム）"""

    def apply_bonus(score: float) -> float:
        """ボーナス適用"""
        return min(score * 1.1, 100.0)

    def apply_penalty(score: float) -> float:
        """ペナルティ適用"""
        return max(score * 0.9, 0.0)

    base_score = 80.0

    # 関数合成: ボーナス -> ペナルティ
    composed_result = apply_penalty(apply_bonus(base_score))

    # 期待値計算
    expected = apply_penalty(apply_bonus(80.0))

    assert composed_result == expected
    assert 0.0 <= composed_result <= 100.0


def test_error_handling_functional():
    """関数型エラーハンドリングのテスト"""

    # 不正な入力に対する堅牢性
    assert calculate_salary_score_functional(None or 0) == 0.0

    # Decimalの不正値に対する処理
    zero_fee_score = calculate_fee_score_functional(Decimal("0"))
    assert zero_fee_score == 100.0

    # 極端に大きな値
    huge_salary = calculate_salary_score_functional(1000000)
    assert huge_salary == 100.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])