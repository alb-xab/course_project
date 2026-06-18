import json
import logging
import math
import re
from typing import Any, Dict, List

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


def cashback_analyze(df: DataFrame, year: int, month: int) -> Dict:
    """
    Проводит анализ возможных кэшбеков категорий и возвращает JSON
    """
    logger.info(f"Анализ кэшбека за {year}-{month:02d}")
    try:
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
            logger.warning("Нет транзакций для анализа кэшбека")
            return {}

        filtered_df["Сумма операции"] = filtered_df["Сумма операции"].abs()
        cashback_by_category = filtered_df.groupby("Категория")["Сумма операции"].sum()
        cashback_by_category = cashback_by_category // 100
        cashback_by_category = cashback_by_category[cashback_by_category > 0]
        result = cashback_by_category.to_dict()
        logger.info(f"Кэшбек по категориям: {result}")
        return result
    except Exception as e:
        logger.error(f"Ошибка анализа кэшбека: {e}")
        return {}


def investment_bank(
    month: str, transactions: List[Dict[str, Any]], limit: int
) -> float:
    logger.info(f"Расчёт ИнвестКопилки: месяц={month}, лимит={limit}")
    total_savings = 0.0
    transaction_count = 0
    expense_count = 0

    try:
        year, month_num = map(int, month.split("-"))
    except ValueError:
        logger.error(f"Неверный формат месяца: {month}. Ожидается YYYY-MM")
        return 0.0

    for transaction in transactions:
        try:
            date = transaction.get("Дата операции")
            amount = transaction.get("Сумма операции")
            if date is None or amount is None:
                continue
            if not date.startswith(f"{year}-{month_num:02d}"):
                continue
            transaction_count += 1
            if amount >= 0:
                continue
            expense_count += 1
            abs_amount = abs(amount)
            round_amount = math.ceil(abs_amount / limit) * limit
            savings = round_amount - abs_amount
            total_savings += savings
        except Exception as e:
            logger.warning(f"Пропущена транзакция из-за ошибки: {e}")
            continue

    result = round(total_savings, 2)
    logger.info(
        f"ИнвестКопилка: обработано {transaction_count} транзакций, "
        f"расходов {expense_count}, накоплено {result}"
    )
    return result


def search_transactions(df: DataFrame, search_str: str) -> str:
    """
    Выполняет поиск по транзакциям по ключевому слову и возвращает найденные результаты
    """
    logger.info(f"Поиск транзакций по строке: '{search_str}'")
    try:
        if not search_str or not isinstance(search_str, str):
            logger.warning("Пустая или некорректная строка поиска")
            return json.dumps([], ensure_ascii=False)

        filter_df = df["Описание"].str.contains(search_str, case=False, na=False) | df[
            "Категория"
        ].str.contains(search_str, case=False, na=False)
        result_df = df.loc[filter_df].copy()
        records = result_df.to_dict(orient="records")
        logger.info(f"Найдено {len(records)} записей")
        return json.dumps(records, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Ошибка при поиске транзакций: {e}")
        return json.dumps([], ensure_ascii=False)


def search_phone_numbers(df: DataFrame) -> str:
    """
    Выполняет поиск по переданной базе данных и выводит все транзакции по номерам
    """
    logger.info("Поиск транзакций с номерами телефонов")
    try:
        phone_pattern = re.compile(
            r"\+[0-9]{1,3}[\s\-]?\(?[0-9]{1,4}\)?[\s\-]?[0-9]{1,4}[\s\-]?[0-9]{1,4}(?:[\s\-]?[0-9]{1,4})?"
        )
        filter_df = df["Описание"].astype(str).str.contains(phone_pattern)
        result_df = df.loc[filter_df].copy()
        records = result_df.to_dict(orient="records")
        logger.info(f"Найдено транзакций с телефонами: {len(records)}")
        return json.dumps(records, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Ошибка при поиске телефонных номеров: {e}")
        return json.dumps([], ensure_ascii=False)


def search_transfers_personal(df: DataFrame) -> str:
    """
    Функция для поиска переводов физическим лицам по переданной базе данных
    """
    logger.info("Поиск переводов физическим лицам")
    search_pattern = re.compile(r"\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.")

    try:
        filter_df = (df["Категория"] == "Переводы") & df["Описание"].str.contains(
            search_pattern, na=False
        )
        result_df = df.loc[filter_df].copy()
        records = result_df.to_dict(orient="records")
        logger.info(f"Найдено переводов физлицам: {len(records)}")
        return json.dumps(records, ensure_ascii=False, default=str)
    except Exception as e:
        logger.error(f"Ошибка при поиске переводов физлицам: {e}")
        return json.dumps([], ensure_ascii=False)
