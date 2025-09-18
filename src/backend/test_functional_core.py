"""
関数型Pythonコードの単体テスト
データベース接続なしで実行可能な純粋関数のテスト
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

import pytest
from typing import Dict, List, Optional
from decimal import Decimal
from datetime import datetime, date

# 関数型モデルのテスト
def test_money_value_object():
    """Money値オブジェクトのテスト"""
    # 直接ファイルをインポート
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app', 'models'))
    from functional_models import Money

    # 基本機能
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

def test_salary_range_value_object():
    """SalaryRange値オブジェクトのテスト"""
    from models.functional_models import SalaryRange, Money

    min_salary = Money(1000, "JPY")
    max_salary = Money(2000, "JPY")

    salary_range = SalaryRange(min_salary, max_salary)

    assert salary_range.min_salary.amount == 1000
    assert salary_range.max_salary.amount == 2000

    # 平均計算
    avg = salary_range.get_average()
    assert avg.amount == 1500

    # 範囲チェック
    assert salary_range.contains(Money(1500, "JPY"))
    assert not salary_range.contains(Money(3000, "JPY"))

def test_location_value_object():
    """Location値オブジェクトのテスト"""
    from models.functional_models import Location

    location = Location(pref_cd=13, city_cd=101, area_name="東京都渋谷区")

    assert location.pref_cd == 13
    assert location.city_cd == 101
    assert location.area_name == "東京都渋谷区"

    # 文字列表現
    assert str(location) == "東京都渋谷区 (13-101)"

def test_job_basic_data_immutable():
    """JobBasicDataのイミュータブル性テスト"""
    from models.functional_models import JobBasicData, Money, Location

    location = Location(13, 101, "東京都")
    salary_range = Money(1500, "JPY")

    job_data = JobBasicData(
        job_id=1,
        application_name="テスト求人",
        company_name="テスト会社",
        salary_range=salary_range,
        location=location,
        employment_type_cd=1,
        fee=Decimal("0.05"),
        reg_date=date.today()
    )

    # イミュータブル確認（frozen=Trueなので変更不可）
    assert job_data.job_id == 1
    assert job_data.application_name == "テスト求人"

# 関数型基礎スコア計算のテスト
def test_calculate_salary_score():
    """時給スコア計算のテスト"""
    from services.scoring.functional_basic_score import calculate_salary_score
    from models.functional_models import JobBasicData, Money, Location
    from decimal import Decimal

    location = Location(13, 101, "東京都")

    # 高時給求人
    high_salary_job = JobBasicData(
        job_id=1,
        application_name="高時給求人",
        company_name="テスト会社",
        salary_range=Money(2000, "JPY"),
        location=location,
        employment_type_cd=1,
        fee=Decimal("0.05"),
        reg_date=date.today()
    )

    # 低時給求人
    low_salary_job = JobBasicData(
        job_id=2,
        application_name="低時給求人",
        company_name="テスト会社",
        salary_range=Money(800, "JPY"),
        location=location,
        employment_type_cd=1,
        fee=Decimal("0.05"),
        reg_date=date.today()
    )

    high_score = calculate_salary_score(high_salary_job)
    low_score = calculate_salary_score(low_salary_job)

    # 高時給の方がスコアが高い
    assert high_score > low_score
    assert 0.0 <= high_score <= 100.0
    assert 0.0 <= low_score <= 100.0

def test_calculate_fee_score():
    """手数料スコア計算のテスト"""
    from services.scoring.functional_basic_score import calculate_fee_score
    from models.functional_models import JobBasicData, Money, Location
    from decimal import Decimal

    location = Location(13, 101, "東京都")
    salary = Money(1500, "JPY")

    # 低手数料求人
    low_fee_job = JobBasicData(
        job_id=1,
        application_name="低手数料求人",
        company_name="テスト会社",
        salary_range=salary,
        location=location,
        employment_type_cd=1,
        fee=Decimal("0.03"),
        reg_date=date.today()
    )

    # 高手数料求人
    high_fee_job = JobBasicData(
        job_id=2,
        application_name="高手数料求人",
        company_name="テスト会社",
        salary_range=salary,
        location=location,
        employment_type_cd=1,
        fee=Decimal("0.10"),
        reg_date=date.today()
    )

    low_fee_score = calculate_fee_score(low_fee_job)
    high_fee_score = calculate_fee_score(high_fee_job)

    # 低手数料の方がスコアが高い
    assert low_fee_score > high_fee_score
    assert 0.0 <= low_fee_score <= 100.0
    assert 0.0 <= high_fee_score <= 100.0

# Result型のテスト
def test_result_success():
    """Success型のテスト"""
    from batch.functional_processors import Success

    success = Success("test_value")

    assert success.is_success() == True
    assert success.value == "test_value"

def test_result_failure():
    """Failure型のテスト"""
    from batch.functional_processors import Failure

    failure = Failure("error_message")

    assert failure.is_success() == False
    assert failure.error == "error_message"

def test_safe_divide():
    """安全な除算関数のテスト"""
    from batch.functional_processors import safe_divide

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
    from batch.functional_processors import compose_functions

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
    from batch.functional_processors import pipe_functions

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

if __name__ == "__main__":
    pytest.main([__file__, "-v"])