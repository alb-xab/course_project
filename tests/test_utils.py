from datetime import datetime
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from requests import RequestException

from src.utils import (actual_period, expenses_response, get_card_summary_info,
                       get_currency_rate, get_period_dates, get_stock,
                       get_top_transactions, incomes_response,
                       load_user_settings, parse_date, process_transactions,
                       sort_by_category, time_greeting)


@pytest.fixture
def temp_settings_path(tmp_path):
    import json

    settings = {
        "user_currencies": ["USD", "EUR"],
        "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"],
    }
    filepath = tmp_path / "user_settings.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(settings, f)
    return str(filepath)


def test_load_user_settings_file_not_found(tmp_path):
    non_existent = tmp_path / "no_file.json"
    settings = load_user_settings(str(non_existent))
    assert settings == {
        "user_currencies": ["USD", "EUR"],
        "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"],
    }


def test_load_user_settings_invalid_json(tmp_path):
    bad_file = tmp_path / "bad.json"
    bad_file.write_text("not a json", encoding="utf-8")
    settings = load_user_settings(str(bad_file))
    assert settings == {
        "user_currencies": ["USD", "EUR"],
        "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"],
    }


def test_time_greeting():
    greeting = time_greeting()
    assert isinstance(greeting, str)
    assert len(greeting) > 0
    assert greeting in ["Доброе утро", "Добрый день", "Добрый вечер", "Доброй ночи"]


def test_get_period_dates_month():
    result = get_period_dates("15-03-2020 12:30:00", "M")
    assert result == ["01.03.2020 00:00:00", "15.03.2020 12:30:00"]


def test_get_period_dates_week():
    result = get_period_dates("15-03-2020 12:30:00", "W")
    assert result == ["09.03.2020 00:00:00", "15.03.2020 12:30:00"]


def test_get_period_dates_year():
    result = get_period_dates("15-03-2020 12:30:00", "Y")
    assert result == ["01.01.2020 00:00:00", "15.03.2020 12:30:00"]


def test_get_period_dates_all():
    result = get_period_dates("15-03-2020 12:30:00", "ALL")
    assert result == ["01.01.1900 00:00:00", "15.03.2020 12:30:00"]


def test_actual_period_default_format():
    result = actual_period("2020-03-15 12:30:00")
    assert result == ["01.03.2020 00:00:00", "15.03.2020 12:30:00"]


def test_parse_date_valid():
    dt = parse_date("15.03.2020 12:30:00")
    assert dt == datetime(2020, 3, 15, 12, 30)


def test_parse_date_none():
    dt = parse_date(None)
    assert isinstance(dt, datetime)


def test_parse_date_invalid():
    with pytest.raises(ValueError):
        parse_date("не дата")


def test_process_transactions_basic(temp_excel_path):
    period = ["01.03.2020 00:00:00", "30.04.2020 23:59:59"]
    df, sorted_df, expenses_df, abs_df = process_transactions(period, temp_excel_path)
    assert len(sorted_df) == 3
    assert len(expenses_df) == 3
    assert all(abs_df["Сумма операции"] >= 0) or abs_df.empty


def test_process_transactions_empty_period(temp_excel_path):
    period = ["01.01.2019 00:00:00", "01.01.2019 23:59:59"]
    _, sorted_df, expenses_df, abs_df = process_transactions(period, temp_excel_path)
    assert sorted_df.empty
    assert expenses_df.empty


def test_get_card_summary_info():
    df = pd.DataFrame(
        {
            "Номер карты": ["*7197", "*7197", "*5091"],
            "Сумма операции": [-100.0, -200.0, -50.0],
        }
    )
    result = get_card_summary_info(df)
    assert len(result) == 2
    for card in result:
        assert card["total_spent"] <= 0


def test_get_card_summary_info_empty():
    empty_df = pd.DataFrame(columns=["Дата операции", "Сумма операции", "Номер карты"])
    result = get_card_summary_info(empty_df)
    assert result == []


def test_get_top_transactions(sample_transactions):
    result = get_top_transactions(sample_transactions)
    assert len(result) <= 5
    for item in result:
        assert "date" in item
        assert "amount" in item
        assert "category" in item
        assert "description" in item

    amounts = [item["amount"] for item in result]
    assert amounts == sorted(amounts, reverse=True)


def test_get_top_transactions_empty():
    empty_df = pd.DataFrame(
        columns=["Дата операции", "Сумма операции", "Категория", "Описание"]
    )
    result = get_top_transactions(empty_df)
    assert result == []


def test_sort_by_category_expenses(sample_transactions):
    result = sort_by_category(sample_transactions, -1)
    assert isinstance(result, dict)
    for amount in result.values():
        assert amount >= 0


def test_sort_by_category_income(sample_transactions):
    result = sort_by_category(sample_transactions, 1)
    assert result == {"Пополнения": 500}


def test_sort_by_category_empty():
    empty_df = pd.DataFrame(columns=["Категория", "Сумма операции"])
    assert sort_by_category(empty_df, -1) == {}
    assert sort_by_category(empty_df, 1) == {}


def test_expenses_response():
    data = {"Супермаркеты": 1000, "Транспорт": 300, "Наличные": 500, "Переводы": 200}
    resp = expenses_response(data)
    assert resp["total_amount"] == 2000
    main_categories = [item["category"] for item in resp["main"]]
    assert "Супермаркеты" in main_categories
    assert "Транспорт" in main_categories
    transfers = resp["transfers_and_cash"]
    assert len(transfers) == 2
    assert transfers[0]["category"] in ("Наличные", "Переводы")


def test_incomes_response():
    data = {"Зарплата": 5000, "Подработка": 1000}
    resp = incomes_response(data)
    assert resp["total_amount"] == 6000
    assert len(resp["main"]) == 2
    assert resp["main"][0]["amount"] == 5000


@patch("src.utils.requests.get")
def test_get_currency_rate_success(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "success": True,
        "rates": {"USD": 75.5, "EUR": 90.2},
    }
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response
    with patch("src.utils.os.getenv", return_value="fake_api_key"):
        result = get_currency_rate(["USD", "EUR"])
    assert len(result) == 2
    assert result[0] == {"currency": "USD", "rate": 75.5}
    assert result[1] == {"currency": "EUR", "rate": 90.2}


@patch("src.utils.requests.get")
def test_get_currency_rate_no_api_key(mock_get):
    with patch("src.utils.os.getenv", return_value=None):
        with pytest.raises(ValueError):
            get_currency_rate(["USD"])


@patch("src.utils.requests.get")
def test_get_stock_success(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {"Global Quote": {"05. price": "150.25"}}
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response
    with patch("src.utils.os.getenv", return_value="fake_api_key"):
        result = get_stock(["AAPL"])
    assert result == [{"stock": "AAPL", "price": 150.25}]


@patch("src.utils.requests.get")
def test_get_stock_no_data(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {}
    mock_response.raise_for_status = MagicMock()
    mock_get.return_value = mock_response
    with patch("src.utils.os.getenv", return_value="fake_api_key"):
        result = get_stock(["INVALID"])
    assert result == []


@patch("src.utils.requests.get")
def test_get_stock_network_error(mock_get):
    mock_get.side_effect = RequestException("Connection error")
    with patch("src.utils.os.getenv", return_value="fake_api_key"):
        result = get_stock(["AAPL"])
    assert result == []
