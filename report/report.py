"""Модуль «Отчёт»: сводная статистика по штату, ФОТ, отпускам и экспорт CSV."""

from __future__ import annotations

import datetime

from database.db import get_connection
from ui.helpers import calc_days, esc, fmt_money, status_badge


def render_report() -> tuple[str, str]:
    with get_connection() as conn:
        stats = conn.execute(
            """
            SELECT
              COUNT(*) AS total_emp,
              SUM(CASE WHEN status = 'Активен' THEN 1 ELSE 0 END) AS active_emp,
              SUM(CASE WHEN status = 'В отпуске' THEN 1 ELSE 0 END) AS on_vac_emp,
              SUM(CASE WHEN status = 'Уволен' THEN 1 ELSE 0 END) AS fired_emp
            FROM employees
            """
        ).fetchone()

        payroll = conn.execute(
            """
            SELECT
              COALESCE(SUM(p.salary), 0) AS total_payroll,
              COALESCE(AVG(p.salary), 0) AS avg_salary
            FROM employees e
            JOIN positions p ON p.id = e.position_id
            WHERE e.status != 'Уволен'
            """
        ).fetchone()

        by_position = conn.execute(
            """
            SELECT
              p.title,
              p.salary,
              COUNT(e.id) AS emp_count,
              COALESCE(COUNT(e.id) * p.salary, 0) AS pos_payroll
            FROM positions p
            LEFT JOIN employees e ON e.position_id = p.id AND e.status != 'Уволен'
            GROUP BY p.id
            ORDER BY emp_count DESC, p.title
            """
        ).fetchall()

        vac_summary = conn.execute(
            """
            SELECT status, COUNT(*) AS cnt
            FROM vacations
            GROUP BY status
            ORDER BY cnt DESC
            """
        ).fetchall()

        upcoming_vacs = conn.execute(
            """
            SELECT v.*, e.full_name, p.title AS position_title
            FROM vacations v
            JOIN employees e ON e.id = v.employee_id
            JOIN positions p ON p.id = e.position_id
            WHERE v.status IN ('В отпуске', 'Запланирован')
            ORDER BY v.start_date ASC
            """
        ).fetchall()

    total_emp = stats["total_emp"] or 0
    active_emp = stats["active_emp"] or 0
    on_vac_emp = stats["on_vac_emp"] or 0
    fired_emp = stats["fired_emp"] or 0
    working_emp = total_emp - fired_emp

    pos_rows = "".join(
        f"""
        <tr>
          <td><strong>{esc(r['title'])}</strong></td>
          <td class="num">{fmt_money(r['salary'])}</td>
          <td class="num">{r['emp_count']}</td>
          <td class="num">{fmt_money(r['pos_payroll'])}</td>
        </tr>
        """
        for r in by_position
    )

    vac_stat_rows = "".join(
        f"<tr><td>{status_badge(r['status'])}</td><td class='num'>{r['cnt']}</td></tr>"
        for r in vac_summary
    ) or '<tr><td colspan="2" class="empty">Нет данных об отпусках</td></tr>'

    upcoming_rows = "".join(
        f"""
        <tr>
          <td><strong>{esc(v['full_name'])}</strong></td>
          <td>{esc(v['position_title'])}</td>
          <td>{esc(v['vac_type'])}</td>
          <td>{esc(v['start_date'])} — {esc(v['end_date'])}</td>
          <td class="num">{calc_days(v['start_date'], v['end_date'])} дн.</td>
          <td>{status_badge(v['status'])}</td>
        </tr>
        """
        for v in upcoming_vacs
    ) or '<tr><td colspan="6" class="empty">Активных или запланированных отпусков нет.</td></tr>'

    today_str = datetime.date.today().strftime("%d.%m.%Y")

    body = f"""
    <div class="toolbar">
      <h1 style="margin:0;">Сводный кадровый отчёт <small style="font-size:14px; color:var(--muted); font-weight:400;">на {today_str}</small></h1>
      <div class="actions no-print">
        <a href="/report/export_employees.csv" class="btn btn-secondary">Скачать сотрудников (CSV)</a>
        <a href="/report/export_vacations.csv" class="btn btn-secondary">Скачать отпуска (CSV)</a>
        <button type="button" class="btn btn-primary" onclick="window.print()">Печать</button>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi">
        <div class="kpi-label">В штате (без уволенных)</div>
        <div class="kpi-value">{working_emp}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Активны / В отпуске</div>
        <div class="kpi-value">{active_emp} / {on_vac_emp}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Месячный ФОТ</div>
        <div class="kpi-value">{fmt_money(payroll['total_payroll'])}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">Средний оклад</div>
        <div class="kpi-value">{fmt_money(payroll['avg_salary'])}</div>
      </div>
    </div>

    <div class="card">
      <h2>Штатная расстановка по должностям</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Должность</th>
              <th class="num">Оклад</th>
              <th class="num">В штате</th>
              <th class="num">ФОТ по должности</th>
            </tr>
          </thead>
          <tbody>
            {pos_rows or '<tr><td colspan="4" class="empty">Должностей пока нет.</td></tr>'}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Сводка по статусам отпусков</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Статус</th>
              <th class="num">Количество записей</th>
            </tr>
          </thead>
          <tbody>{vac_stat_rows}</tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Текущие и запланированные отпуска</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Сотрудник</th>
              <th>Должность</th>
              <th>Вид отпуска</th>
              <th>Период</th>
              <th class="num">Дней</th>
              <th>Статус</th>
            </tr>
          </thead>
          <tbody>{upcoming_rows}</tbody>
        </table>
      </div>
    </div>
    """
    return "Отчёт", body


def get_employees_csv_data() -> tuple[list[str], list[list[object]]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT e.full_name, p.title, e.department, e.hire_date, e.phone, e.email, p.salary, e.status
            FROM employees e
            JOIN positions p ON p.id = e.position_id
            ORDER BY e.full_name
            """
        ).fetchall()
    headers = ["ФИО", "Должность", "Отдел", "Дата приёма", "Телефон", "Email", "Оклад", "Статус"]
    return headers, [list(r) for r in rows]


def get_vacations_csv_data() -> tuple[list[str], list[list[object]]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT e.full_name, p.title, v.vac_type, v.start_date, v.end_date, v.status, v.comment
            FROM vacations v
            JOIN employees e ON e.id = v.employee_id
            JOIN positions p ON p.id = e.position_id
            ORDER BY v.start_date DESC
            """
        ).fetchall()
    headers = ["Сотрудник", "Должность", "Вид отпуска", "Начало", "Окончание", "Дней", "Статус", "Комментарий"]
    data_rows = [[r[0], r[1], r[2], r[3], r[4], calc_days(r[3], r[4]), r[5], r[6]] for r in rows]
    return headers, data_rows
