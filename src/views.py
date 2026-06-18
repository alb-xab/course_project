import logging
from typing import Any, Dict

from utils import (actual_period, expenses_response, get_card_summary_info,
                   get_currency_rate, get_period_dates, get_stock,
                   get_top_transactions, incomes_response, load_user_settings,
                   process_transactions, sort_by_category, time_greeting)

logger = logging.getLogger("views")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("logs/views.log", mode="w", encoding="utf-8")
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)


def main_info(date_time: str) -> Dict[str, Any]:
    """
    Главная функция принимающая время и возвращающая информацию
    по пользователю от начала текущего месяца до сегодняшнего дня в формате JSON-ответа.
    """
    logger.info(
        f"Начало работы функции main_info с переданным аргументом date_time = {date_time}"
    )
    settings = load_user_settings("../data/user_settings.json")
    logger.debug("Настройки пользователя загружены")

    logger.info("Определение приветствия по времени.")
    greeting = time_greeting()
    logger.debug(f"Приветствие: {greeting}")
    try:
        time_period = actual_period(date_time)
        logger.info(f"Рассчитанный период: {time_period}")

        _, _, expenses_df, for_top_df = process_transactions(
            time_period, "../data/operations.xlsx"
        )
        logger.info(
            "Транзакции обработаны. Получено два словаря для дальнейших расчётов"
        )
    except Exception as e:
        logger.error(f"Ошибка обработки транзакций: {e}")
        return {"error": "Не удалось обработать транзакции"}
    try:
        cards = get_card_summary_info(expenses_df)
        logger.info(f"Получена информация по картам. Обнаружено {len(cards)}")
    except Exception as e:
        logger.error(f"Ошибка получения данных по картам - {e}")
        cards = []
    try:
        top_transactions = get_top_transactions(for_top_df)
        logger.info(f"Загружены топ транзакций: {len(top_transactions)} шт")
    except Exception as e:
        logger.error(f"Ошибка получения данных по топовым транзакциям - {e}")
        top_transactions = []

    try:
        currency_rates = get_currency_rate(settings["user_currencies"])
        logger.info("Курсы валют получены")
    except Exception as e:
        logger.error(f"Ошибка получения курсов валют: {e}")
        currency_rates = []

    try:
        stock_prices = get_stock(settings["user_stocks"])
        logger.info("Цены акций получены")
    except Exception as e:
        logger.error(f"Ошибка получения цен акций: {e}")
        stock_prices = []

    data = {
        "greeting": greeting,
        "cards": cards,
        "top_transactions": top_transactions,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
    logger.info("Завершение работы main_info")
    return data


def events_info(date_time: str, range_events: str = "M") -> Dict[str, Any]:
    """
    Главная функция "События", предоставляющая сводку по расходам и поступлениям в выбранный период,
    а также дополнительно предоставляющая информацию о курсе валют и стоимости акций
    """
    logger.info(
        f"Начало работы функции events_info с переданным аргументом date_time = {date_time} "
        f"и range_events = {range_events}"
    )
    settings = load_user_settings("../data/user_settings.json")
    logger.debug("Настройки пользователя загружены")

    try:
        period = get_period_dates(date_time, range_events)
        logger.info(f"Период опеределён: {period}")
        _, sorted_df, _, _ = process_transactions(period, "../data/operations.xlsx")
        logger.info("Успешная обработка транзакций.")
    except Exception as e:
        logger.error(f"Ошибка получения данных за период: {e}")
        return {"error": "Не удалось обработать запрос"}

    try:
        logger.info("Начало работы функции получения базы данных по расходам.")
        expenses = sort_by_category(sorted_df, -1)
        logger.info("Начало работы функции получения базы данных по доходам.")
        incomes = sort_by_category(sorted_df, 1)

        logger.info("Начало работы функции получения отчёта по расходам.")
        expenses_resp = expenses_response(expenses)
        logger.info("Начало работы функции получения отчёта по доходам.")
        incomes_resp = incomes_response(incomes)
        logger.info("Расходы и доходы рассчитаны")
    except Exception as e:
        logger.error(f"Ошибка расчёта расходов/доходов: {e}")
        expenses_resp = {"total_amount": 0, "main": [], "transfers_and_cash": []}
        incomes_resp = {"total_amount": 0, "main": []}

    try:
        currency_rates = get_currency_rate(settings["user_currencies"])
        logger.info("Курсы валют получены")
    except Exception as e:
        logger.error(f"Ошибка получения курсов валют: {e}")
        currency_rates = []

    try:
        stock_prices = get_stock(settings["user_stocks"])
        logger.info("Цены акций получены")
    except Exception as e:
        logger.error(f"Ошибка получения цен акций: {e}")
        stock_prices = []

    data = {
        "expenses": expenses_resp,
        "income": incomes_resp,
        "currency_rates": currency_rates,
        "stock_prices": stock_prices,
    }
    logger.info("Работа функции events_info успешно завершена!")
    return data
