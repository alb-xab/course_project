import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union

import pandas as pd
import requests
from dotenv import load_dotenv
from pandas import DataFrame, Series

load_dotenv()


logger = logging.getLogger("utils")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("logs/utils.log", mode="w", encoding="utf-8")
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)


def load_user_settings(path_to_json) -> Dict[str, List[str]]:
    """Загружает пользовательские настройки из JSON-файла"""
    try:
        with open(path_to_json, "r", encoding="utf-8") as file:
            settings = json.load(file)

        return settings
    except FileNotFoundError:
        return {
            "user_currencies": ["USD", "EUR"],
            "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"],
        }
    except Exception as e:
        return {
            "user_currencies": ["USD", "EUR"],
            "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"],
        }


def time_greeting() -> str:
    """
    Определяет приветствие исходя из текущего времени и возвращает его
    """

    user_datetime = datetime.now().hour
    if 5 <= user_datetime <= 12:
        return "Доброе утро"
    elif 12 <= user_datetime <= 18:
        return "Добрый день"
    elif 18 <= user_datetime <= 22:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def get_period_dates(date_time: str, period: str = "M") -> list[str]:
    """
    Вычисляет начальную и конечную дату периода на основе входной даты и типа периода.
    """
    dt = datetime.strptime(date_time, "%d-%m-%Y %H:%M:%S")
    end_date = dt

    if period == "W":
        start_date = dt - timedelta(days=dt.weekday())
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "M":
        start_date = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == "Y":
        start_date = dt.replace(
            month=1, day=1, hour=0, minute=0, second=0, microsecond=0
        )
    elif period == "ALL":
        start_date = datetime(1900, 1, 1)
    else:
        start_date = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    return [
        start_date.strftime("%d.%m.%Y %H:%M:%S"),
        end_date.strftime("%d.%m.%Y %H:%M:%S"),
    ]


def actual_period(date_time: str, format_date: str = "%Y-%m-%d %H:%M:%S") -> list[str]:
    """
    Функция получающая дату и создающая период с начала переданного месяца по переданный день.
    """

    dt = datetime.strptime(date_time, format_date)
    start_month = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return [start_month.strftime("%d.%m.%Y %H:%M:%S"), dt.strftime("%d.%m.%Y %H:%M:%S")]


def parse_date(date_str: Optional[str]) -> datetime:
    """
    Преобразует строку с датой в объект datetime.
    Если date_str не передан, возвращает текущую дату (без времени).
    """
    fmt = "%d.%m.%Y %H:%M:%S"

    if date_str is None:
        return datetime.now()
    else:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            raise ValueError(
                f"Не форматировать дату: {date_str}. "
                f"Ожидаются форматы: YYYY-MM-DD, DD.MM.YYYY или DD.MM.YYYY HH:MM:SS"
            )


def process_transactions(
    period_date: list[str], path: str
) -> tuple[DataFrame, Any, Any, Any]:
    """
    Функция принимающая путь к файлу xlsx и период времени, в котором и нужно провести некоторый функционал
    """
    df = pd.read_excel(path)
    df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True)
    start_date = period_date[0]
    end_date = period_date[1]

    filtered_df = df[
        (df["Дата операции"] >= start_date) & (df["Дата операции"] <= end_date)
    ]
    sorted_df = filtered_df.sort_values(by="Дата операции", ascending=True)

    expenses_df = sorted_df[sorted_df["Сумма операции"] < 0].copy()
    expenses_abs_df = sorted_df.copy()
    expenses_abs_df["Сумма операции"] = expenses_abs_df["Сумма операции"].abs()
    return df, sorted_df, expenses_df, expenses_abs_df


def filter_last_three_months(df: pd.DataFrame, end_date: datetime) -> pd.DataFrame:
    """
    Фильтрует DataFrame, оставляя транзакции за последние 3 месяца до end_date.
    Предполагается, что столбец 'Дата операции' приведён к datetime.
    """
    if not pd.api.types.is_datetime64_any_dtype(df["Дата операции"]):
        df = df.copy()
        df["Дата операции"] = pd.to_datetime(
            df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce"
        )
    start_date = end_date - timedelta(days=90)
    mask = (df["Дата операции"] >= start_date) & (df["Дата операции"] <= end_date)
    return df.loc[mask].copy()


def get_card_summary_info(df: DataFrame) -> list[Any]:
    """
    Функция для получения информации по картам пользователя.
    Номер карты, сумма расходов и кэшбэк
    """

    if df.empty or "Номер карты" not in df.columns:
        return []

    card_groups = df.groupby("Номер карты")
    cards = []

    for card_numbers, group in card_groups:
        card_str = str(card_numbers)
        if len(card_str) >= 4:
            last_digits = card_str[-4:]
        else:
            last_digits = card_str

        total_spent = float(round(group["Сумма операции"].sum(), 2))
        cashback = float(round(abs(total_spent) / 100, 2))

        cards.append(
            {
                "last_digits": last_digits,
                "total_spent": total_spent,
                "cashback": cashback,
            }
        )

    return cards


def get_top_transactions(df: DataFrame) -> list[Any] | None:
    """
    Функция вывода топ 5 операций, произведённых в полученной DF
    :param df:
    :return:
    """
    if df.empty:
        return []

    top_df = df.nlargest(5, "Сумма операции")

    top_transactions = []

    for _, row in top_df.iterrows():
        date_str = row["Дата операции"].strftime("%d.%m.%Y")
        top_transactions.append(
            {
                "date": date_str,
                "amount": row["Сумма операции"],
                "category": row.get("Категория", ""),
                "description": row.get("Описание", ""),
            }
        )
    return top_transactions


def get_currency_rate(user_currencies: List[str]) -> List[Dict[str, Union[str, float]]]:
    """
    Получает текущие курсы валют относительно RUB.

    """
    api_key = os.getenv("API_KEY_CONVERSION")
    if not api_key:
        raise ValueError(
            "API ключ отсутствует. Установите переменную окружения API_KEY_CONVERSION"
        )

    symbols = ",".join(user_currencies)
    url = (
        f"https://api.apilayer.com/exchangerates_data/latest?symbols={symbols}&base=RUB"
    )

    headers = {"apikey": api_key}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:

        raise

    try:
        result = response.json()
    except ValueError as e:

        raise RuntimeError("Некорректный ответ от API (не JSON)")

    if not result.get("success", False):
        error_info = result.get("error", {}).get("info", "Неизвестная ошибка")

        raise RuntimeError(f"Ошибка API: {error_info}")

    rates = result.get("rates", {})
    currency_rates = []

    for currency in user_currencies:
        if currency in rates:
            rate = round(rates[currency], 2)
            currency_rates.append({"currency": currency, "rate": rate})
        else:
            currency_rates.append({"currency": currency, "rate": 0.0})

    return currency_rates


def get_stock(user_stocks):
    """
    Функция для получения информации через API по акциям, выбранным пользователем
    """
    stocks_rates = []
    url = f"https://www.alphavantage.co/query"

    api_key = os.getenv("API_KEY_STACK")
    if not api_key:
        raise ValueError(
            "API ключ отсутствует. Установите переменную окружения API_KEY_STACK"
        )

    for ticker in user_stocks:
        params = {"function": "GLOBAL_QUOTE", "symbol": ticker, "apikey": api_key}

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            quote = data.get("Global Quote", {})
            if quote:
                price_str = quote.get("05. price")
                if price_str:
                    price = float(price_str)
                    stocks_rates.append({"stock": ticker, "price": price})
                else:
                    print(f"Нет цены для {ticker}")
            else:
                print(f"Нет данных для {ticker} (возможно, неверный тикер)")

        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса для {ticker}: {e}")
        except (KeyError, ValueError) as e:
            print(f"Ошибка парсинга данных для {ticker}: {e}")

    return stocks_rates


def sort_by_category(df: DataFrame, sign: int) -> Dict:
    """
    Функция для сортировки расходов или поступлений.
    """
    if df.empty:
        return {}

    if sign == 1:
        mask = df["Сумма операции"] > 0
    else:
        mask = df["Сумма операции"] < 0

    filtered = df[mask].copy()
    if filtered.empty:
        return {}

    if sign == -1:
        filtered["Сумма"] = filtered["Сумма операции"].abs()
    else:
        filtered["Сумма"] = filtered["Сумма операции"]

    grouped = filtered.groupby("Категория")["Сумма"].sum().round().astype(int).to_dict()
    return grouped


def expenses_response(database: Dict[str, float]) -> Dict[str, Any]:
    """
    Формирует структуру ответа для расходов.
    """
    total = sum(database.values())

    transfers_cash = {}
    main_categories = {}
    for cat, amount in database.items():
        if cat in ("Наличные", "Переводы"):
            transfers_cash[cat] = amount
        else:
            main_categories[cat] = amount

    sorted_main = sorted(main_categories.items(), key=lambda x: x[1], reverse=True)
    top7 = sorted_main[:7]
    rest = sorted_main[7:]

    main_list = [{"category": cat, "amount": amt} for cat, amt in top7]
    if rest:
        rest_sum = sum(amt for _, amt in rest)
        main_list.append({"category": "Остальное", "amount": rest_sum})

    transfers_list = [
        {"category": cat, "amount": amt}
        for cat, amt in sorted(transfers_cash.items(), key=lambda x: x[1], reverse=True)
    ]

    return {
        "total_amount": int(total),
        "main": main_list,
        "transfers_and_cash": transfers_list,
    }


def incomes_response(database: Dict[str, float]) -> Dict[str, Any]:
    """
    Формирует структуру ответа для поступлений.
    """
    total = sum(database.values())
    sorted_items = sorted(database.items(), key=lambda x: x[1], reverse=True)
    main_list = [{"category": cat, "amount": amt} for cat, amt in sorted_items]

    return {"total_amount": int(total), "main": main_list}
