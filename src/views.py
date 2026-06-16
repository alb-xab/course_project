from typing import Any, Dict

from utils import (
    actual_period,
    get_card_summary_info,
    get_currency_rate,
    get_stock,
    get_top_transactions,
    load_user_settings,
    process_transactions,
    time_greeting,
    sort_by_category,
    get_period_dates,
    incomes_response,
    expenses_response,
)


def main_info(date_time: str) -> Dict[str, Any]:
    """
    Главная функция принимающая время и возвращающая информацию
    по пользователю от начала текущего месяца до сегодняшнего дня в формате JSON-ответа.
    """
    setting = load_user_settings("../data/user_settings.json")
    greeting = time_greeting()
    time_period = actual_period(date_time)
    expenses_df, for_top_df = process_transactions(
        time_period, "../data/operations.xlsx"
    )
    cards = get_card_summary_info(expenses_df)
    top_transactions = get_top_transactions(for_top_df)
    currency_rates = get_currency_rate(setting["user_currencies"])
    stock_prices = get_stock(setting["user_stocks"])

    data = {
        "greeting": greeting,
        "cards": cards,
        "top_transactions": top_transactions,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }

    return data


if __name__ == "__main__":
    time_period = actual_period("2020-06-20 15:30:00")
    expenses_df, for_top_df = process_transactions(
        time_period, "../data/operations.xlsx"
    )
    print(sort_by_category(expenses_df))


def events_info(date_time: str, range_events: str = "M") -> Dict[str, Any]:
    """
    Главная функция "События", предоставляющая сводку по расходам и поступлениям в выбранный период,
    а также дополнительно предоставляющая информацию о курсе валют и стоимости акций
    """

    settings = load_user_settings("../data/user_settings.json")
    period = get_period_dates(date_time, range_events)
    df, top_df = process_transactions(period, "../data/operations.xlsx")

    expenses = sort_by_category(df, -1)
    incomes = sort_by_category(df, 1)

    expenses_resp = expenses_response(expenses)
    incomes_resp = incomes_response(incomes)
    currency_rates = get_currency_rate(settings["user_currencies"])
    stock_prices = get_stock(settings["user_stocks"])

    data = {
        "expenses": expenses_resp,
        "incomes": incomes_resp,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
    return data
