import json
import logging
import re
from typing import Dict, List, Any

import pandas as pd
from pandas import DataFrame

logger = logging.getLogger("services")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("logs/services.log", mode="w", encoding="utf-8")
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)


def cashback_anylyze(df: DataFrame, year: int, month: int) -> Dict:
    """
    Проводит анализ кэшбеков категорий и возвращает JSON
    :return:
    """
    df["Дата операции"] = pd.to_datetime(
        df["Дата операции"], format="%d.%m.%Y %H:%M:%S"
    )
    filter_df = (
        (df["Дата операции"].dt.year == year)
        & (df["Дата операции"].dt.month == month)
        & (df["Сумма операции"] < 0)
        & (~df["Категория"].isin(["Переводы", "Наличные"]))
    )

    filtered_df = df.loc[filter_df]
    if filtered_df.empty:
        return {}
    filtered_df["Сумма операции"] = filtered_df["Сумма операции"].abs()
    cashback_by_category = filtered_df.groupby("Категория")["Сумма операции"].sum()
    cashback_by_category = cashback_by_category // 100
    cashback_by_category = cashback_by_category[cashback_by_category > 0]
    result = cashback_by_category.to_dict()

    return result


def investment_bank(
    month: str, transactions: List[Dict[str, Any]], limit: int
) -> float | None:
    """
    Расчёт ИнвестКопилки
    """
    total_savings = 0.0
    transaction_count = 0
    expense_count = 0

    try:
        year, month_num = map(int, month.split("-"))
    except ValueError:
        raise ValueError("month должен быть в формате 'YYYY-MM'")

    for transaction in transactions:
        try:
            date = transaction["Дата операции"]
            amount = transaction["Сумма операции"]
        except KeyError as e:
            continue
        if not date.startswith(f"{year}-{month_num:02d}"):
            continue

        transaction_count += 1

        if amount >= 0:
            continue

        expense_count += 1
        abs_amount = abs(amount)
        round_amount = ((abs_amount + limit - 1) // limit) * limit
        savings = abs_amount - round_amount
        total_savings += savings
    return round(total_savings, 2)


def search_transactions(df: DataFrame, search_str: str) -> str:
    """
    Выполняет поиск по транзакциям по ключевому слову и возвращает найденные результаты
    """
    if not search_str or not isinstance(search_str, str):
        return json.dumps([], ensure_ascii=False)
    filter_df = df["Описание"].str.contains(search_str, case=False, na=False) | df[
        "Категория"
    ].str.contains(search_str, case=False, na=False)
    result_df = df.loc[filter_df].copy()
    records = result_df.to_dict(orient="records")
    return json.dumps(records, ensure_ascii=False, default=str)


def search_phone_numbers(df: DataFrame) -> str:
    """
    Выполняет поиск по переданной базе данных и выводит все транзакции по номерам
    """
    phone_pattern = re.compile(
        r"\+[0-9]{1,3}[\s\-]?\(?[0-9]{1,4}\)?[\s\-]?[0-9]{1,4}[\s\-]?[0-9]{1,4}(?:[\s\-]?[0-9]{1,4})?"
    )
    filter_df = df["Описание"].astype(str).str.contains(phone_pattern)
    result_df = df.loc[filter_df].copy

    return json.dumps(
        result_df.to_dict(orient="records"), ensure_ascii=False, default=str
    )


def search_transfers_personal(df: DataFrame) -> str:
    """
    Функция для поиска переводов физическим лицам по переданной базе данных
    """
    search_pattern = re.compile(r"\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.")
    filter_df = (df["Категория"] == "Переводы") & df["Описание"].contains(
        search_pattern
    )
    result_df = df.loc[filter_df].copy()
    return json.dumps(
        result_df.to_dict(orient="records"), ensure_ascii=False, default=str
    )


# if __name__ == "__main__":
#     df, _, _, _ = process_transactions(["20.02.2020 15:30:00", "01.02.2020 00:00:00"], "../data/operations.xlsx")
#     analysis = cashback_anylyze(df, year=2020, month=2)
#     print(json.dumps(analysis, indent=4, ensure_ascii=False))
