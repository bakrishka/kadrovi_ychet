"""Модуль «Главная» (home): сводка по системе и навигация по модулям."""

from __future__ import annotations

from database.db import get_connection
from ui.helpers import fmt_money


def render_home() -> tuple[str, str]:
    with get_connection() as conn:
        emp_total = conn.execute("SELECT COUNT(*) FROM employees WHERE status != 'Уволен'").fetchone()[0]
        on_vac = conn.execute("SELECT COUNT(*) FROM employees WHERE status = 'В отпуске'").fetchone()[0]
        pos_total = conn.execute("SELECT COUNT(*) FROM positions").fetchone()[0]
        payroll = conn.execute(
            """
            SELECT COALESCE(SUM(p.salary), 0)
            FROM employees e
            JOIN positions p ON p.id = e.position_id
            WHERE e.status != 'Уволен'
            """
        ).fetchone()[0]

    body = f"""
    <h1>Система кадрового учёта</h1>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">Сотрудников в штате</div>
        <div class="kpi-value">{emp_total}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Сейчас в отпуске</div>
        <div class="kpi-value">{on_vac}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Должностей в справочнике</div>
        <div class="kpi-value">{pos_total}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Месячный ФОТ</div>
        <div class="kpi-value">{fmt_money(payroll)}</div>
      </div>
    </div>

    <div class="menu-grid">
      <a href="/employees" class="menu-card">
        <h3>Сотрудники</h3>
        <p>Личные карточки, отделы, даты приёма, контакты и текущие статусы работников.</p>
      </a>
      <a href="/positions" class="menu-card">
        <h3>Должности</h3>
        <p>Справочник должностей, базовые оклады, описания и штатная численность.</p>
      </a>
      <a href="/vacations" class="menu-card">
        <h3>Отпуска</h3>
        <p>График отпусков, расчёт количества дней и автоматическое обновление статусов.</p>
      </a>
      <a href="/search" class="menu-card">
        <h3>Поиск</h3>
        <p>Быстрый поиск по ФИО, отделу и контактам, фильтрация по должностям и датам.</p>
      </a>
      <a href="/report" class="menu-card">
        <h3>Отчёт</h3>
        <p>Сводная статистика по штату и ФОТ, печатная версия и выгрузка таблиц в CSV.</p>
      </a>
    </div>
    """
    return "Главная", body
