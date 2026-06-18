import logging
import os
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Optional, cast

import pandas as pd

from src.utils import parse_date

logger = logging.getLogger("reports")
logger.setLevel(logging.INFO)
file_handler = logging.FileHandler("logs/reports.log", mode="w", encoding="utf-8")
file_formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)


def report_decorator(filename: Optional[str] = None) -> Callable:
    """
    Декоратор для функций-отчётов. Записывает результат в JSON-файл.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            logger.info(f"Запуск отчёта: {func.__name__}")
            result = func(*args, **kwargs)

            if not isinstance(result, pd.DataFrame):
                logger.warning(
                    f"Результат {func.__name__} не является DataFrame, запись не производится"
                )
                return result
            df = cast(pd.DataFrame, result)

            try:
                json_str = df.to_json(
                    orient="records", force_ascii=False, date_format="iso"
                )
            except Exception as e:
                logger.error(f"Ошибка преобразования DataFrame в JSON: {e}")
                return df

            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                default_name = f"report_{func.__name__}_{timestamp}.json"
            else:
                default_name = filename

            os.makedirs("reports", exist_ok=True)
            filepath = os.path.join("reports", default_name)
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(json_str)
                logger.info(f"Отчёт сохранён в {filepath}")
            except Exception as e:
                logger.error(f"Ошибка записи отчёта {filepath}: {e}")

            return df

        return wrapper

    return decorator


def filter_last_three_months(df: pd.DataFrame, end_date: datetime) -> pd.DataFrame:
    """
    Фильтрует DataFrame, оставляя транзакции за последние 3 месяца до end_date.
    Если дата не передана, берётся текущая дата.
    """
    logger.info(f"Фильтрация за последние 3 месяца до {end_date.date()}")
    if not pd.api.types.is_datetime64_any_dtype(df["Дата операции"]):
        df = df.copy()
        df["Дата операции"] = pd.to_datetime(
            df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce"
        )
    start_date = end_date - timedelta(days=90)
    mask = (df["Дата операции"] >= start_date) & (df["Дата операции"] <= end_date)
    result = df.loc[mask].copy()
    logger.debug(f"После фильтрации: {len(result)} записей")
    return result


@report_decorator()
def spending_by_category(
    transactions: pd.DataFrame, category: str, date: Optional[str] = None
) -> pd.DataFrame:
    """
    Возвращает траты по заданной категории за последние три месяца (от переданной даты).
    """
    logger.info(f"Отчёт spending_by_category: категория='{category}', date={date}")
    try:
        end_date = parse_date(date)
        df_period = filter_last_three_months(transactions, end_date)
        mask = (df_period["Категория"] == category) & (df_period["Сумма операции"] < 0)
        result = df_period.loc[mask].copy()
        logger.info(f"Траты по категории '{category}': {len(result)} транзакций")
        return result
    except Exception as e:
        logger.error(f"Ошибка в spending_by_category: {e}")
        return pd.DataFrame()


@report_decorator()
def spending_by_weekday(
    transactions: pd.DataFrame, date: Optional[str] = None
) -> pd.DataFrame:
    """
    Возвращает средние траты в каждый из дней недели за последние три месяца.
    """
    logger.info(f"Отчёт spending_by_weekday: date={date}")
    try:
        end_date = parse_date(date)
        df_period = filter_last_three_months(transactions, end_date)
        expenses = df_period[df_period["Сумма операции"] < 0].copy()
        if expenses.empty:
            logger.warning("Нет расходов за указанный период")
            return pd.DataFrame(columns=["День недели", "Средние траты"])

        expenses["День недели"] = expenses["Дата операции"].dt.weekday
        expenses["Сумма трат"] = expenses["Сумма операции"].abs()
        avg_spending = (
            expenses.groupby("День недели")["Сумма трат"].mean().reset_index()
        )

        days_map = {
            0: "Понедельник",
            1: "Вторник",
            2: "Среда",
            3: "Четверг",
            4: "Пятница",
            5: "Суббота",
            6: "Воскресенье",
        }
        avg_spending["День недели"] = avg_spending["День недели"].map(days_map)
        avg_spending = avg_spending[["День недели", "Сумма трат"]]
        avg_spending.columns = ["День недели", "Средние траты"]
        logger.info("Средние траты по дням недели рассчитаны")
        return avg_spending
    except Exception as e:
        logger.error(f"Ошибка в spending_by_weekday: {e}")
        return pd.DataFrame(columns=["День недели", "Средние траты"])


@report_decorator()
def spending_by_workday(
    transactions: pd.DataFrame, date: Optional[str] = None
) -> pd.DataFrame:
    """
    Возвращает средние траты в рабочий и в выходной день за последние три месяца.
    """
    logger.info(f"Отчёт spending_by_workday: date={date}")
    try:
        end_date = parse_date(date)
        df_period = filter_last_three_months(transactions, end_date)
        expenses = df_period[df_period["Сумма операции"] < 0].copy()
        if expenses.empty:
            logger.warning("Нет расходов за указанный период")
            return pd.DataFrame(columns=["Тип дня", "Средние траты"])

        expenses["День недели"] = expenses["Дата операции"].dt.weekday
        expenses["Сумма трат"] = expenses["Сумма операции"].abs()
        expenses["Тип дня"] = expenses["День недели"].apply(
            lambda x: "Рабочий" if x < 5 else "Выходной"
        )

        avg_spending = expenses.groupby("Тип дня")["Сумма трат"].mean().reset_index()
        avg_spending.columns = ["Тип дня", "Средние траты"]
        logger.info("Средние траты в рабочие/выходные дни рассчитаны")
        return avg_spending
    except Exception as e:
        logger.error(f"Ошибка в spending_by_workday: {e}")
        return pd.DataFrame(columns=["Тип дня", "Средние траты"])
