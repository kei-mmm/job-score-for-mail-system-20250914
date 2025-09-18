"""
関数型Pythonコードの単体テスト（基本機能）
外部依存なしで実行可能な基本関数のテスト
"""

import pytest
from dataclasses import dataclass
from typing import Union
from decimal import Decimal


# 基本的なResult型の実装とテスト
@dataclass(frozen=True)
class Success:
    value: any

    def is_success(self) -> bool:
        return True


@dataclass(frozen=True)
class Failure:
    error: str

    def is_success(self) -> bool:
        return False


Result = Union[Success, Failure]


def safe_divide(a: float, b: float) -> Result:
    """安全な除算関数"""
    if b == 0:
        return Failure("ゼロ除算エラー")
    return Success(a / b)


def compose_functions(f, g):
    """関数合成: f(g(x))"""
    def composed(x):
        return f(g(x))
    return composed


def pipe_functions(value, *functions):
    """パイプライン処理: 値を順次関数に適用"""
    result = value
    for func in functions:
        result = func(result)
    return result


# 基本的なMoney値オブジェクト
@dataclass(frozen=True)
class Money:
    """通貨を含む金額の値オブジェクト"""
    amount: int
    currency: str = "JPY"

    def add(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError("通貨が異なります")
        return Money(self.amount + other.amount, self.currency)

    def multiply(self, factor: float) -> 'Money':
        return Money(int(self.amount * factor), self.currency)


# 基本的なスコア計算関数
def calculate_salary_score(salary: int) -> float:
    """時給ベースのスコア計算"""
    if salary <= 0:
        return 0.0

    # 1500円を基準とした正規化
    base_salary = 1500
    if salary >= base_salary * 2:
        return 100.0
    elif salary <= base_salary * 0.5:
        return 10.0
    else:
        # 線形スケーリング
        return 10.0 + (salary - base_salary * 0.5) / (base_salary * 1.5) * 90.0


def calculate_fee_score(fee_rate: float) -> float:
    """手数料ベースのスコア計算（低手数料ほど高スコア）"""
    if fee_rate <= 0:
        return 100.0
    elif fee_rate >= 0.15:
        return 10.0
    else:
        # 手数料が低いほど高いスコア
        return 100.0 - (fee_rate / 0.15) * 90.0


# テスト関数群
def test_result_success():
    """Success型のテスト"""
    success = Success("test_value")

    assert success.is_success() == True
    assert success.value == "test_value"


def test_result_failure():
    """Failure型のテスト"""
    failure = Failure("error_message")

    assert failure.is_success() == False
    assert failure.error == "error_message"


def test_safe_divide():
    """安全な除算関数のテスト"""
    # 正常ケース
    result = safe_divide(10, 2)
    assert result.is_success() == True
    assert result.value == 5.0

    # ゼロ除算エラー
    result = safe_divide(10, 0)
    assert result.is_success() == False
    assert "ゼロ除算" in result.error


def test_compose_functions():
    """関数合成のテスト"""
    def add_one(x):
        return x + 1

    def multiply_two(x):
        return x * 2

    # f(g(x)) の形で合成
    composed = compose_functions(multiply_two, add_one)
    result = composed(5)

    # (5 + 1) * 2 = 12
    assert result == 12


def test_pipe_functions():
    """パイプライン処理のテスト"""
    def add_one(x):
        return x + 1

    def multiply_two(x):
        return x * 2

    def subtract_three(x):
        return x - 3

    # パイプライン: x -> add_one -> multiply_two -> subtract_three
    result = pipe_functions(5, add_one, multiply_two, subtract_three)

    # ((5 + 1) * 2) - 3 = 9
    assert result == 9


def test_money_value_object():
    """Money値オブジェクトのテスト"""
    money1 = Money(1000, "JPY")
    money2 = Money(2000, "JPY")

    assert money1.amount == 1000
    assert money1.currency == "JPY"

    # 加算
    result = money1.add(money2)
    assert result.amount == 3000
    assert result.currency == "JPY"

    # イミュータブル確認
    assert money1.amount == 1000  # 元のオブジェクトは変更されない

    # 通貨不一致エラー
    money_usd = Money(100, "USD")
    with pytest.raises(ValueError):
        money1.add(money_usd)


def test_money_multiply():
    """Money乗算のテスト"""
    money = Money(1000, "JPY")

    result = money.multiply(1.5)
    assert result.amount == 1500
    assert result.currency == "JPY"

    # 元のオブジェクトは変更されない
    assert money.amount == 1000


def test_calculate_salary_score():
    """時給スコア計算のテスト"""
    # 高時給
    high_score = calculate_salary_score(2000)
    # 標準時給
    standard_score = calculate_salary_score(1500)
    # 低時給
    low_score = calculate_salary_score(800)

    # スコア順序の確認
    assert high_score > standard_score > low_score

    # スコア範囲の確認
    assert 0.0 <= high_score <= 100.0
    assert 0.0 <= standard_score <= 100.0
    assert 0.0 <= low_score <= 100.0

    # 極端な値のテスト
    assert calculate_salary_score(0) == 0.0
    assert calculate_salary_score(3000) == 100.0


def test_calculate_fee_score():
    """手数料スコア計算のテスト"""
    # 低手数料
    low_fee_score = calculate_fee_score(0.03)
    # 標準手数料
    standard_fee_score = calculate_fee_score(0.08)
    # 高手数料
    high_fee_score = calculate_fee_score(0.15)

    # 低手数料の方がスコアが高い
    assert low_fee_score > standard_fee_score > high_fee_score

    # スコア範囲の確認
    assert 0.0 <= low_fee_score <= 100.0
    assert 0.0 <= standard_fee_score <= 100.0
    assert 0.0 <= high_fee_score <= 100.0

    # 極端な値のテスト
    assert calculate_fee_score(0) == 100.0
    assert calculate_fee_score(0.20) == 10.0


def test_immutable_dataclass():
    """Immutableデータクラスのテスト"""
    money = Money(1000, "JPY")

    # frozen=True により属性変更が不可能
    with pytest.raises(Exception):  # FrozenInstanceError
        money.amount = 2000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])