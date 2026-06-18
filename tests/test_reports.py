from datetime import datetime

import pandas as pd

from src.reports import (filter_last_three_months, spending_by_category,
                         spending_by_weekday, spending_by_workday)


def test_filter_last_three_months(sample_transactions):
    end_date = datetime(2020, 7, 15)
    result = filter_last_three_months(sample_transactions, end_date)
    assert len(result) == 5
    dates = result["Дата операции"].dt.strftime("%d.%m.%Y")
    assert "15.03.2020" not in dates.values
    assert "10.01.2020" not in dates.values


def test_spending_by_category_basic(sample_transactions):
    result = spending_by_category(
        sample_transactions, "Супермаркеты", "01.07.2020 00:00:00"
    )
    assert len(result) == 2
    assert result["Сумма операции"].sum() == -450.0
    assert all(result["Категория"] == "Супермаркеты")


def test_spending_by_category_not_found(sample_transactions):
    result = spending_by_category(
        sample_transactions, "Рестораны", "01.07.2020 00:00:00"
    )
    assert result.empty


def test_spending_by_category_ignores_income(sample_transactions):
    result = spending_by_category(
        sample_transactions, "Пополнения", "01.07.2020 00:00:00"
    )
    assert result.empty


def test_spending_by_weekday_returns_correct_columns(sample_transactions):
    result = spending_by_weekday(sample_transactions, "01.07.2020 00:00:00")
    assert list(result.columns) == ["День недели", "Средние траты"]
    assert len(result) > 0
    valid_days = {
        "Понедельник",
        "Вторник",
        "Среда",
        "Четверг",
        "Пятница",
        "Суббота",
        "Воскресенье",
    }
    assert set(result["День недели"]).issubset(valid_days)


def test_spending_by_weekday_empty_df():
    empty_df = pd.DataFrame(columns=["Дата операции", "Категория", "Сумма операции"])
    result = spending_by_weekday(empty_df)
    assert result.empty


def test_spending_by_workday_basic(sample_transactions):
    result = spending_by_workday(sample_transactions, "01.07.2020 00:00:00")
    assert list(result.columns) == ["Тип дня", "Средние траты"]
    types = result["Тип дня"].tolist()
    assert "Рабочий" in types or "Выходной" in types


def test_spending_by_workday_empty():
    empty_df = pd.DataFrame(columns=["Дата операции", "Категория", "Сумма операции"])
    result = spending_by_workday(empty_df)
    assert result.empty
