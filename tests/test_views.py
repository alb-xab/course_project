from unittest.mock import patch

import pandas as pd

from src.views import events_info, main_info


def test_main_info_success():
    fake_settings = {"user_currencies": ["USD", "EUR"], "user_stocks": ["AAPL"]}
    fake_greeting = "Добрый день"
    fake_period = ["01.03.2020 00:00:00", "15.03.2020 12:30:00"]

    df = pd.DataFrame()
    sorted_df = pd.DataFrame()
    expenses_df = pd.DataFrame({"Сумма операции": [-100, -200]})
    for_top_df = pd.DataFrame({"Сумма операции": [100, 200]})

    fake_cards = [{"last_digits": "1234", "total_spent": -300, "cashback": 3.0}]
    fake_top = [
        {"date": "15.03.2020", "amount": 200, "category": "Еда", "description": "..."}
    ]
    fake_currencies = [{"currency": "USD", "rate": 75.5}]
    fake_stocks = [{"stock": "AAPL", "price": 150.0}]

    with patch(
        "src.views.load_user_settings", return_value=fake_settings
    ) as mock_load, patch(
        "src.views.time_greeting", return_value=fake_greeting
    ) as mock_greet, patch(
        "src.views.actual_period", return_value=fake_period
    ) as mock_period, patch(
        "src.views.process_transactions",
        return_value=(df, sorted_df, expenses_df, for_top_df),
    ) as mock_trans, patch(
        "src.views.get_card_summary_info", return_value=fake_cards
    ) as mock_cards, patch(
        "src.views.get_top_transactions", return_value=fake_top
    ) as mock_top, patch(
        "src.views.get_currency_rate", return_value=fake_currencies
    ) as mock_curr, patch(
        "src.views.get_stock", return_value=fake_stocks
    ) as mock_stock:

        result = main_info("2020-03-15 12:30:00")

        mock_load.assert_called_once_with("../data/user_settings.json")
        mock_greet.assert_called_once()
        mock_period.assert_called_once_with("2020-03-15 12:30:00")
        mock_trans.assert_called_once_with(fake_period, "../data/operations.xlsx")
        mock_cards.assert_called_once_with(expenses_df)
        mock_top.assert_called_once_with(for_top_df)
        mock_curr.assert_called_once_with(fake_settings["user_currencies"])
        mock_stock.assert_called_once_with(fake_settings["user_stocks"])

        assert result == {
            "greeting": fake_greeting,
            "cards": fake_cards,
            "top_transactions": fake_top,
            "currency_rates": fake_currencies,
            "stock_prices": fake_stocks,
        }


def test_main_info_process_transactions_error():
    with patch("src.views.load_user_settings", return_value={}), patch(
        "src.views.time_greeting", return_value="Добрый день"
    ), patch("src.views.actual_period", return_value=[]), patch(
        "src.views.process_transactions", side_effect=Exception("Файл не найден")
    ):

        result = main_info("2020-03-15 12:30:00")
        assert result == {"error": "Не удалось обработать транзакции"}


def test_main_info_partial_failures():
    fake_settings = {"user_currencies": ["USD"], "user_stocks": ["TSLA"]}
    with patch("src.views.load_user_settings", return_value=fake_settings), patch(
        "src.views.time_greeting", return_value="Доброе утро"
    ), patch("src.views.actual_period", return_value=[]), patch(
        "src.views.process_transactions",
        return_value=(pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()),
    ), patch(
        "src.views.get_card_summary_info", side_effect=ValueError("Нет карт")
    ), patch(
        "src.views.get_top_transactions", return_value=[]
    ), patch(
        "src.views.get_currency_rate", side_effect=RuntimeError("API error")
    ), patch(
        "src.views.get_stock", side_effect=RuntimeError("Stock error")
    ):

        result = main_info("2020-03-15 12:30:00")
        assert result["cards"] == []
        assert result["top_transactions"] == []
        assert result["currency_rates"] == []
        assert result["stock_prices"] == []


def test_events_info_success():
    fake_settings = {"user_currencies": ["USD"], "user_stocks": ["AAPL"]}
    period = ["01.03.2020 00:00:00", "15.03.2020 12:30:00"]
    sorted_df = pd.DataFrame(
        {
            "Сумма операции": [-100, -50, 200, -30],
            "Категория": ["Еда", "Транспорт", "Зарплата", "Еда"],
        }
    )
    expenses_dict = {"Еда": 130, "Транспорт": 50}
    incomes_dict = {"Зарплата": 200}

    expenses_resp = {
        "total_amount": 180,
        "main": [
            {"category": "Еда", "amount": 130},
            {"category": "Транспорт", "amount": 50},
        ],
        "transfers_and_cash": [],
    }
    incomes_resp = {
        "total_amount": 200,
        "main": [{"category": "Зарплата", "amount": 200}],
    }
    fake_curr = [{"currency": "USD", "rate": 75.0}]
    fake_stock = [{"stock": "AAPL", "price": 150.0}]

    with patch("src.views.load_user_settings", return_value=fake_settings), patch(
        "src.views.get_period_dates", return_value=period
    ) as mock_period, patch(
        "src.views.process_transactions", return_value=(None, sorted_df, None, None)
    ) as mock_trans, patch(
        "src.views.sort_by_category"
    ) as mock_sort, patch(
        "src.views.expenses_response", return_value=expenses_resp
    ) as mock_exp, patch(
        "src.views.incomes_response", return_value=incomes_resp
    ) as mock_inc, patch(
        "src.views.get_currency_rate", return_value=fake_curr
    ) as mock_curr, patch(
        "src.views.get_stock", return_value=fake_stock
    ) as mock_stock:

        mock_sort.side_effect = [expenses_dict, incomes_dict]

        result = events_info("15-03-2020 12:30:00", "M")

        mock_period.assert_called_once_with("15-03-2020 12:30:00", "M")
        mock_trans.assert_called_once_with(period, "../data/operations.xlsx")
        assert mock_sort.call_count == 2
        mock_sort.assert_any_call(sorted_df, -1)
        mock_sort.assert_any_call(sorted_df, 1)
        mock_exp.assert_called_once_with(expenses_dict)
        mock_inc.assert_called_once_with(incomes_dict)
        mock_curr.assert_called_once_with(fake_settings["user_currencies"])
        mock_stock.assert_called_once_with(fake_settings["user_stocks"])

        expected = {
            "expenses": expenses_resp,
            "income": incomes_resp,
            "currency_rates": fake_curr,
            "stock_prices": fake_stock,
        }
        assert result == expected


def test_events_info_period_error():
    with patch("src.views.load_user_settings", return_value={}), patch(
        "src.views.get_period_dates", side_effect=ValueError("Wrong format")
    ):
        result = events_info("неправильная дата")
        assert result == {"error": "Не удалось обработать запрос"}


def test_events_info_process_transactions_error():
    with patch("src.views.load_user_settings", return_value={}), patch(
        "src.views.get_period_dates", return_value=[]
    ), patch("src.views.process_transactions", side_effect=Exception("IO Error")):
        result = events_info("15-03-2020 12:30:00")
        assert result == {"error": "Не удалось обработать запрос"}


def test_events_info_partial_errors_currency_stock():
    sorted_df = pd.DataFrame({"Сумма операции": [], "Категория": []})
    with patch(
        "src.views.load_user_settings",
        return_value={"user_currencies": [], "user_stocks": []},
    ), patch("src.views.get_period_dates", return_value=[]), patch(
        "src.views.process_transactions", return_value=(None, sorted_df, None, None)
    ), patch(
        "src.views.sort_by_category", return_value={}
    ), patch(
        "src.views.expenses_response",
        return_value={"total_amount": 0, "main": [], "transfers_and_cash": []},
    ), patch(
        "src.views.incomes_response", return_value={"total_amount": 0, "main": []}
    ), patch(
        "src.views.get_currency_rate", side_effect=RuntimeError("API down")
    ), patch(
        "src.views.get_stock", side_effect=RuntimeError("API down")
    ):
        result = events_info("15-03-2020 12:30:00")
        assert result["currency_rates"] == []
        assert result["stock_prices"] == []
