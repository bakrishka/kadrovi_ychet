"""Модуль работы с локальной базой данных SQLite."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = str(PROJECT_ROOT / "hr_database.db")

EMPLOYEE_STATUSES = ["Активен", "В отпуске", "Уволен"]
VACATION_TYPES = [
    "Ежегодный оплачиваемый",
    "За свой счёт",
    "Учебный",
    "Больничный",
]
VACATION_STATUSES = ["Запланирован", "В отпуске", "Завершён", "Отменён"]


def get_db_path() -> str:
    return os.environ.get("HR_DB_PATH", DEFAULT_DB_PATH)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Создаёт таблицы БД и добавляет демонстрационные записи при первом запуске."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                salary REAL NOT NULL DEFAULT 0,
                description TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                position_id INTEGER NOT NULL,
                department TEXT NOT NULL DEFAULT '',
                hire_date TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Активен',
                FOREIGN KEY (position_id) REFERENCES positions(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS vacations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                vac_type TEXT NOT NULL DEFAULT 'Ежегодный оплачиваемый',
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Запланирован',
                comment TEXT DEFAULT '',
                FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
            );
            """
        )

        count = conn.execute("SELECT COUNT(*) FROM positions").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO positions (title, salary, description) VALUES (?, ?, ?)",
                [
                    ("Менеджер по персоналу", 85000, "Подбор персонала и ведение кадрового делопроизводства"),
                    ("Разработчик Python", 160000, "Разработка и поддержка внутренних сервисов"),
                    ("Бухгалтер", 95000, "Расчёт заработной платы и налоговая отчётность"),
                    ("Руководитель отдела", 185000, "Управление командой и планирование задач"),
                ],
            )
            conn.executemany(
                """
                INSERT INTO employees (full_name, position_id, department, hire_date, phone, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    ("Иванов Алексей Сергеевич", 2, "ИТ-отдел", "2023-03-15", "+7 (900) 111-22-33", "ivanov@company.ru", "Активен"),
                    ("Петрова Елена Владимировна", 1, "Отдел кадров", "2022-09-01", "+7 (900) 222-33-44", "petrova@company.ru", "Активен"),
                    ("Сидоров Дмитрий Андреевич", 4, "ИТ-отдел", "2021-05-10", "+7 (900) 333-44-55", "sidorov@company.ru", "В отпуске"),
                    ("Козлова Мария Игоревна", 3, "Бухгалтерия", "2024-01-12", "+7 (900) 444-55-66", "kozlova@company.ru", "Активен"),
                ],
            )
            conn.executemany(
                """
                INSERT INTO vacations (employee_id, vac_type, start_date, end_date, status, comment)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (3, "Ежегодный оплачиваемый", "2026-12-10", "2026-12-24", "В отпуске", "Плановый отпуск по графику"),
                    (1, "Ежегодный оплачиваемый", "2027-01-15", "2027-01-28", "Запланирован", "Зимний отпуск"),
                    (2, "Учебный", "2026-11-02", "2026-11-10", "Завершён", "Повышение квалификации"),
                ],
            )
