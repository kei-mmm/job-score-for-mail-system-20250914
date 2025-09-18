"""
関数型モデルのみのテスト
外部依存なしでモデルクラスのみをテスト
"""

import pytest
import sys
import os
import importlib.util


def load_module_from_file(module_name: str, file_path: str):
    """ファイルから直接モジュールを読み込む"""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module {module_name} from {file_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_money_value_object():
    """Money値オブジェクトのテスト"""
    # functional_models.pyを直接読み込み
    models_path = os.path.join(os.path.dirname(__file__), 'app', 'models', 'functional_models.py')
    models = load_module_from_file('functional_models', models_path)

    Money = models.Money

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


def test_location_value_object():
    """Location値オブジェクトのテスト"""
    models_path = os.path.join(os.path.dirname(__file__), 'app', 'models', 'functional_models.py')
    models = load_module_from_file('functional_models', models_path)

    Location = models.Location

    location = Location(pref_cd=13, city_cd=101, area_name="東京都渋谷区")

    assert location.pref_cd == 13
    assert location.city_cd == 101
    assert location.area_name == "東京都渋谷区"

    # 文字列表現
    assert str(location) == "東京都渋谷区 (13-101)"


def test_salary_range_value_object():
    """SalaryRange値オブジェクトのテスト"""
    models_path = os.path.join(os.path.dirname(__file__), 'app', 'models', 'functional_models.py')
    models = load_module_from_file('functional_models', models_path)

    Money = models.Money
    SalaryRange = models.SalaryRange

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


def test_employment_type_enum():
    """雇用形態Enumのテスト"""
    models_path = os.path.join(os.path.dirname(__file__), 'app', 'models', 'functional_models.py')
    models = load_module_from_file('functional_models', models_path)

    EmploymentType = models.EmploymentType

    assert EmploymentType.FULL_TIME.value == 1
    assert EmploymentType.PART_TIME.value == 3
    assert EmploymentType.CONTRACT.value == 6
    assert EmploymentType.TEMPORARY.value == 8


def test_action_type_enum():
    """アクションタイプEnumのテスト"""
    models_path = os.path.join(os.path.dirname(__file__), 'app', 'models', 'functional_models.py')
    models = load_module_from_file('functional_models', models_path)

    ActionType = models.ActionType

    assert ActionType.VIEWED.value == "viewed"
    assert ActionType.APPLIED.value == "applied"
    assert ActionType.BOOKMARKED.value == "bookmarked"
    assert ActionType.CLICKED.value == "clicked"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])