import json

import pandas as pd

from src.services import (cashback_analyze, investment_bank,
                          search_phone_numbers, search_transactions,
                          search_transfers_personal)


def test_cashback_analyze_basic(sample_transactions_raw):
    result = cashback_analyze(sample_transactions_raw, 2020, 5)
    assert result == {"Супермаркеты": 3}  # 300 / 100 = 3


def test_cashback_analyze_no_transactions(sample_transactions_raw):
    result = cashback_analyze(sample_transactions_raw, 2021, 1)
    assert result == {}


def test_cashback_analyze_excludes_cash_transfers(sample_transactions_raw):
    """Переводы и наличные игнорируются."""
    df = sample_transactions_raw.copy()
    df.loc[len(df)] = ["10.05.2020 12:00:00", "Переводы", -500.0, "Перевод другу"]
    df.loc[len(df)] = ["11.05.2020 13:00:00", "Наличные", -1000.0, "Снятие наличных"]
    result = cashback_analyze(df, 2020, 5)
    assert "Переводы" not in result
    assert "Наличные" not in result


def test_investment_bank_basic(sample_transactions_dicts):
    result = investment_bank("2020-05", sample_transactions_dicts, 10)
    assert round(result, 2) == 18.04


def test_investment_bank_wrong_month_format():
    result = investment_bank("май-2020", [], 10)
    assert result == 0.0


def test_investment_bank_no_transactions():
    result = investment_bank("2020-05", [], 10)
    assert result == 0.0


def test_investment_bank_all_income(sample_transactions_dicts):
    transactions = [
        {"Дата операции": "2020-05-01 09:00:00", "Сумма операции": 100.0},
        {"Дата операции": "2020-05-02 10:00:00", "Сумма операции": 0.0},
    ]
    assert investment_bank("2020-05", transactions, 10) == 0.0


def test_search_transactions_found(sample_transactions):
    result = search_transactions(sample_transactions, "Магнит")
    records = json.loads(result)
    assert len(records) == 1
    assert records[0]["Описание"] == "Магнит"

    result2 = search_transactions(sample_transactions, "Супермаркеты")
    records2 = json.loads(result2)
    assert len(records2) >= 3


def test_search_transactions_not_found(sample_transactions):
    result = search_transactions(sample_transactions, "Ресторан")
    assert json.loads(result) == []


def test_search_transactions_empty_query(sample_transactions):
    result = search_transactions(sample_transactions, "")
    assert json.loads(result) == []


def test_search_transactions_invalid_type(sample_transactions):
    result = search_transactions(sample_transactions, 123)
    assert json.loads(result) == []


def test_search_phone_numbers_found():
    df = pd.DataFrame(
        {
            "Описание": [
                "Пополнение +7 916-123-45-67",
                "Магнит",
                "Перевод +7(999)1234567",
            ],
            "Категория": ["Пополнения", "Супермаркеты", "Переводы"],
            "Сумма операции": [100, -50, -200],
        }
    )
    result = search_phone_numbers(df)
    records = json.loads(result)
    assert len(records) == 2
    descriptions = [r["Описание"] for r in records]
    assert "Пополнение +7 916-123-45-67" in descriptions


def test_search_phone_numbers_none():
    df = pd.DataFrame(
        {
            "Описание": ["Пятёрочка", "Магнит"],
            "Категория": ["Супермаркеты", "Супермаркеты"],
        }
    )
    result = search_phone_numbers(df)
    assert json.loads(result) == []


def test_search_transfers_personal_found():
    df = pd.DataFrame(
        {
            "Категория": ["Переводы", "Переводы", "Супермаркеты"],
            "Описание": ["Иван И.", "Анна П.", "Пятёрочка"],
        }
    )
    result = search_transfers_personal(df)
    records = json.loads(result)
    assert len(records) == 2


def test_search_transfers_personal_not_found():
    df = pd.DataFrame(
        {
            "Категория": ["Переводы", "Супермаркеты"],
            "Описание": ["Кому-то", "Магнит"],  # "Кому-то" не подходит под шаблон
        }
    )
    result = search_transfers_personal(df)
    assert json.loads(result) == []
