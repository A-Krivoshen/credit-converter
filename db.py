import os
import sqlite3
from datetime import datetime


DB_NAME = "rates.db"


def db_path():
    folder = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(folder, DB_NAME)


def init_db():
    # Таблица курсов. id уникальный, по нему потом обновляем строку.
    try:
        connection = sqlite3.connect(db_path())
        try:
            cursor = connection.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS rates (
                    id INTEGER PRIMARY KEY,
                    currency TEXT,
                    rate REAL,
                    fetched_at TEXT
                )
                """
            )
            connection.commit()
        finally:
            connection.close()
    except sqlite3.Error as e:
        raise Exception(f"Не удалось создать базу: {e}")


def save_rate(id: int, target_currency: str, rate: float):
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    try:
        connection = sqlite3.connect(db_path())
        try:
            cursor = connection.cursor()
            # Запрос из задания: если id уже есть, меняются курс и дата.
            cursor.execute(
                """
                INSERT INTO rates (id, currency, rate, fetched_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    rate = excluded.rate,
                    fetched_at = excluded.fetched_at
                """,
                (id, target_currency, rate, date_str),
            )
            connection.commit()
        finally:
            connection.close()
    except sqlite3.Error as e:
        raise Exception(f"Не удалось записать курс: {e}")


def get_saved_rate(target_currency: str) -> float:
    try:
        connection = sqlite3.connect(db_path())
        try:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT rate FROM rates WHERE currency = ?",
                (target_currency,),
            )
            row = cursor.fetchone()
        finally:
            connection.close()
    except sqlite3.Error as e:
        raise Exception(f"Не удалось прочитать курс: {e}")

    if row is None:
        return 0.0
    return float(row[0])
